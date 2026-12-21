"""Refresh, verify or rebuild the national industry, logistics and county inputs."""

import argparse
import json
import os
import sys
from pathlib import Path

from data import marts

from .cache import database, local, refresh, subset
from .catalog import GROUPS
from .release import encode, group_name, validate
from .store import remote

DEFAULT = Path(__file__).with_name("us-v1.json")


def published(group):
    """Resolve a named group without scanning private directories or selecting latest."""
    for stem in (group, "health-" + group):
        path = DEFAULT.with_name(stem + ".json")
        if path.exists():
            lock = json.loads(path.read_bytes())
            validate(lock)
            if group_name(lock) != group:
                raise ValueError(f"Lock does not describe {group}")
            return path
    return None


def query(root, lock, extra, sql):
    with marts.connect() as db:
        marts.attach(db, database(root, lock), "base")
        for item in extra:
            alias, sep, group = item.partition("=")
            path = published(group) if sep and group in GROUPS else None
            if not path:
                raise ValueError("Use --attach alias=collection with a published collection")
            marts.attach(db, database(root, json.loads(path.read_bytes())), alias)
        db.execute("SET enable_external_access=false")
        db.execute("SET lock_configuration=true")
        marts.query(db, sql)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "sql",
            "list",
            "subset",
            "refresh",
            "check",
            "build",
            "publish",
            "verify",
            "restore",
        ],
    )
    parser.add_argument("--root", type=Path, default=Path(".local/collections"))
    parser.add_argument("--lock", type=Path, default=None)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--collection", choices=GROUPS)
    parser.add_argument("--attach", action="append", default=[], metavar="alias=collection")
    parser.add_argument("-c", "--command")
    args = parser.parse_args()
    if args.action != "sql" and (args.command or args.attach):
        parser.error("--attach and -c are for sql")
    lock_path = args.lock or DEFAULT
    if args.action == "list":
        for group, catalog in GROUPS.items():
            if args.collection and group != args.collection:
                continue
            for key, source in catalog.items():
                print(
                    group, key, source.transport, source.reader, ",".join(source.checks), source.url
                )
        return
    if args.collection and args.action != "subset":
        if args.lock and args.action != "refresh":
            parser.error("Choose either --lock or --collection")
        if not args.lock:
            lock_path = published(args.collection)
            if not lock_path and (args.action != "refresh" or args.only):
                parser.error("No published lock for this group. Supply a private --lock instead.")
    args.root.mkdir(parents=True, exist_ok=True)
    if args.action in {"refresh", "subset"}:
        if not args.out or args.out.exists():
            parser.error(f"{args.action} requires a fresh --out path")
        if args.action == "subset":
            if not args.collection or args.only:
                parser.error("subset needs --collection and does not support --only")
            lock = subset(args.root, json.loads(lock_path.read_bytes()), args.collection)
        else:
            prior = json.loads(lock_path.read_bytes()) if lock_path else None
            lock = refresh(args.root, prior, args.only, args.collection)
        with args.out.open("xb") as f:
            f.write(encode(lock))
        print(lock["counts"])
        return
    if args.only or args.out:
        parser.error("--only and --out are for refresh or subset")
    lock = json.loads(lock_path.read_bytes())
    validate(lock)
    if args.action == "sql":
        query(args.root, lock, args.attach, args.command or sys.stdin.read())
    if args.action in ("publish", "verify", "restore"):
        from data.pubmed.warehouse.storage import R2

        if args.action == "publish":
            local(args.root, lock, "build")
        remote(R2(), lock, args.root, args.action)
    if args.action in ("restore", "check", "build"):
        local(args.root, lock, args.action)


if __name__ == "__main__":
    main()
