"""Read published R2 snapshots by default. Use --root DIR for a local warehouse."""

import argparse
import fcntl
import json
import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from . import catalog, intervals, literature, native, screen
from .acquire import fetch
from .refresh import refresh
from .scratch import save
from .snapshot import (
    CREDIT,
    build,
    check_parts,
    connect,
    current,
    name,
    summary,
    views,
)
from .storage import R2, TIERS, publish, restore, safe_error, verify_remote


def query(db, args, manifest=None, store=None, root=None):
    key = name(manifest) if manifest is not None else None
    text = args.sql or sys.stdin.read()
    statements = db.extract_statements(text)
    if store or args.native:
        allowed = {duckdb.StatementType.SELECT}
        if not args.scratch:
            allowed.add(duckdb.StatementType.EXPLAIN)
        if len(statements) != 1 or statements[0].type not in allowed:
            raise ValueError("Use a single SELECT for read-only queries")
    if store:
        store.attach(db)
        if catalog.open_latest(db, store, key, args.catalog):
            print("Read-only R2 DuckDB catalog", file=sys.stderr)
        else:
            views(db, store.base, manifest["parts"])
    elif not args.native:
        views(db, f"{root}/", manifest["parts"])
    start = time.monotonic()
    result = db.sql(text)
    if result is None:
        raise ValueError("Provide a query returning rows")
    if args.scratch:
        save(result, store, args.days or 1, key)
    elif statements and statements[-1].type == duckdb.StatementType.EXPLAIN:
        for _, plan in result.fetchall():
            print(plan)
    else:
        result.show(max_rows=40, max_width=196)
    print(f"Query: {time.monotonic() - start:.3f}s", file=sys.stderr)


def local_reader(args, root, scope):
    if args.command == "query" and args.cca:
        if not native.path(root, literature.TOPIC).is_file():
            raise ValueError(f"Build the topic file with python -m warehouse.literature {root}")
        with native.open_local(root, literature.TOPIC) as db:
            key, credit = db.sql("SELECT id, credit FROM snapshot").fetchall()[0]
            print(credit, key, "Cholangiocarcinoma (offline)", file=sys.stderr)
            query(db, args)
        return
    with native.open_local(root, scope) as db:
        manifest = native.identity(db)
        key = name(manifest)
        if args.command == "status":
            print(
                "Native", key, manifest["stats"], native.path(root, scope).stat().st_size, "bytes"
            )
        elif args.command == "verify":
            if summary(db, native=True) != manifest["stats"]:
                raise ValueError("Native summary mismatch")
            print(key, json.dumps(manifest["stats"]))
        else:
            print(manifest.get("credit", CREDIT), key, "Native DuckDB (offline)", file=sys.stderr)
            query(db, args, manifest)


def sync(args, root, scope):
    if args.offline:
        store = None
        manifest = current(root, scope)
        if not manifest:
            raise ValueError("Offline sync needs a local manifest")
    else:
        store = R2()
        manifest = store.manifest(args.snapshot or store.latest(scope))
    if manifest["scope"] != scope:
        raise ValueError("Wrong snapshot scope. Use --sample for a sample snapshot.")
    native.sync(root, manifest, store)


def run(args):
    scope = "sample" if args.sample else "full"
    action = args.command
    if action == "refresh" and args.root is None:
        refresh(R2(), scope, args.workers)
        return
    remote = (
        action in ("catalog", "screen")
        or action in ("status", "verify", "query")
        and (args.root is None or args.remote or args.snapshot)
    )
    root = None
    if not remote:
        if args.root is None:
            raise ValueError("--root DIR is required for local operations")
        root = args.root.resolve()
        root.mkdir(parents=True, exist_ok=True)
    if getattr(args, "native", False):
        local_reader(args, root, scope)
        return
    if action in ("fetch", "build", "publish", "refresh", "restore", "sync", "derive"):
        with (root / ".writer.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if action == "sync":
                sync(args, root, scope)
            if action == "derive":
                file = native.path(root, scope)
                if not file.is_file():
                    raise ValueError("Sync the native database first")
                with connect(None, file) as db:
                    native.identity(db)
                    intervals.materialize(db)
            if action in ("fetch", "refresh"):
                prior = current(root, scope) if action == "refresh" else None
                fetch(root, args.sample, prior)
            if action == "restore":
                restore(root, args.snapshot, R2(), args.workers)
            if action in ("build", "refresh"):
                build(root, scope, args.workers)
            if action in ("publish", "refresh"):
                publish(root, scope, R2(), args.workers)
        return
    if remote:
        store = R2()
        manifest = store.manifest(args.snapshot or store.latest(scope))
    else:
        store = None
        manifest = current(root, scope)
        if action == "status":
            print(
                f"{scope}: {sum(1 for _ in root.glob('raw/*/*.xml.gz'))} downloaded, "
                f"{sum(1 for _ in root.glob('cache/keys/*.json'))} cache receipts"
            )
            if not manifest:
                print("No local snapshot yet")
                return
        if not manifest:
            raise ValueError("Build a local snapshot first or provide an R2 snapshot ID")
    if action == "status":
        print("R2" if store else "Local", name(manifest), manifest["stats"])
        print(f"{len(manifest['sources'])} sources, {len(manifest['parts'])} parts")
        return
    print(manifest.get("credit", CREDIT), name(manifest), file=sys.stderr)
    if action in ("catalog", "screen"):
        studies = action == "screen"
        if studies:
            path = catalog.study_path(name(manifest))
            if store.exists(path):
                print("Reusing checked study screen", store.base + path, flush=True)
            else:
                with TemporaryDirectory(dir="/dev/shm", prefix="pubmed-screen-") as directory:
                    file = Path(directory) / "screen.parquet"
                    screen.build(store, manifest, file)
                    store.preserve(file, path, name(manifest))
        catalog.publish(store, manifest, studies)
        return
    if action == "verify":
        if store:
            verify_remote(store, root, manifest)
        else:
            check_parts(root, manifest["parts"], verify=True)
            with duckdb.connect(str(root / f"{scope}.duckdb"), read_only=True) as db:
                if db.execute("SELECT id FROM snapshot").fetchall()[0][0] != name(manifest):
                    raise ValueError("Local catalogue points to a different snapshot")
                if summary(db) != manifest["stats"]:
                    raise ValueError("Local summary mismatch")
        print(json.dumps(manifest["stats"]))
    else:
        with connect(root) as db:
            query(db, args, manifest, store, root)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Directory for local operations")
    parser.add_argument("--sample", action="store_true", help="Use a five-file test snapshot")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd, help_text in {
        "fetch": "Fetch and checksum NLM files",
        "build": "Parse, compact and update the local DuckDB catalogue",
        "publish": "Upload new objects and publish the checked snapshot to R2",
        "refresh": "Increment R2 directly, or fetch, build and publish from --root",
        "catalog": "Publish a view-only DuckDB file to R2 for this snapshot",
        "screen": "Cache the observational study screen and publish its R2 catalog",
        "sync": "Load a published snapshot into a native local DuckDB database",
        "derive": "Cache a local table of ratio estimates and interval checks",
        "restore": "Cache the Parquet from an R2 snapshot and build the local catalogue",
        "status": "Show the published snapshot or local progress",
        "verify": "Check the current snapshot",
        "query": "Run a SQL query (argument or stdin)",
    }.items():
        p = sub.add_parser(cmd, help=help_text)
        if cmd in ("query", "verify", "status", "catalog", "screen"):
            p.add_argument(
                "--remote", action="store_true", help="Read the latest published snapshot from R2"
            )
            p.add_argument("--snapshot", help="Read this exact R2 snapshot, no local files needed")
        if cmd in ("query", "verify", "status"):
            p.add_argument("--native", action="store_true", help="Use only the local DuckDB file")
        if cmd == "sync":
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--snapshot", help="Load this published snapshot")
            mode.add_argument("--offline", action="store_true", help="Require all inputs locally")
        if cmd == "query":
            p.add_argument(
                "--cca", action="store_true", help="Use the local cholangiocarcinoma file"
            )
            p.add_argument("--catalog", action="store_true", help="Require a published R2 catalog")
            p.add_argument(
                "--scratch",
                action="store_true",
                help="Save the SELECT result as expiring R2 Parquet",
            )
            p.add_argument("--days", type=int, choices=TIERS, help="Scratch lifetime (default 1)")
            p.add_argument("sql", nargs="?")
        if cmd == "restore":
            p.add_argument("snapshot")
        if cmd in ("build", "publish", "refresh", "restore"):
            p.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    args = parser.parse_args()
    if args.command in ("catalog", "screen") and args.root:
        parser.error("The R2 catalog and study screen do not use a local root")
    if args.command == "query" and args.cca:
        if args.sample or args.native:
            parser.error("--cca cannot be combined with --sample or --native")
        args.native = True
    if getattr(args, "native", False) and (not args.root or args.remote or args.snapshot):
        parser.error("--native needs --root and cannot use an R2 snapshot")
    if args.command == "query":
        if args.days and not args.scratch:
            parser.error("--days requires --scratch")
        if (args.scratch or args.catalog) and args.root and not (args.snapshot or args.remote):
            parser.error("This option requires an R2 query. Omit --root or add --remote.")
    try:
        if args.command in ("refresh", "publish", "catalog", "screen"):
            # Lock this app's snapshot writers without creating a local warehouse.
            with Path(__file__).open("rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                run(args)
        else:
            run(args)
    except Exception as exc:
        raise SystemExit(f"{args.command} failed: {safe_error(exc)}") from None


if __name__ == "__main__":
    main()
