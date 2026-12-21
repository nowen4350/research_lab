"""Build and query versioned local DuckDB tables."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import duckdb

from data.marts import LOCKS, files, lock_path, open_mart, query, read_lock


def recipes(name, expected, source=None, lookup_file=None):
    family = name.rsplit("-v", 1)[0]
    if match := re.fullmatch("r01-([0-9]{4})", family):
        from data.funding import marts

        if expected is None and not lookup_file:
            raise ValueError("Supply --lookup with the year lookup reference")
        lookup = (
            json.loads(lookup_file.read_bytes())
            if expected is None
            else expected["nodes"]["papers"]["inputs"]
        )
        nodes, variables = marts.recipes(int(match[1]), lookup)
    else:
        from data.pubmed import marts

        if family not in marts.PRODUCTS:
            raise ValueError(f"Unknown mart family {family}")
        nodes, variables = marts.recipes(family, source, expected)
    return nodes, variables


def build_version(args):
    from data.marts.build import build

    name = args.name
    draft = args.command == "draft"
    if draft and lock_path(name).exists():
        raise ValueError("Version already published. Choose a fresh name.")
    expected = None if draft else read_lock(name)
    nodes, variables = recipes(name, expected, args.source, getattr(args, "lookup", None))
    spec = build(name, args.root, args.source, nodes, variables, expected=expected)
    if draft:
        from research.archive_pin import save

        folder = args.root / "mart-drafts"
        folder.mkdir(mode=0o700, exist_ok=True)
        path = folder / lock_path(name).name
        save(path, (json.dumps(spec, indent=2, sort_keys=True) + "\n").encode())
        print(f"Review {path} before adding it to data/marts/locks/")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="List pinned versions and table sizes")
    sub.add_parser("files", help="List only the files needed for one version").add_argument("name")
    for cmd in ("draft", "build", "sql", "check"):
        p = sub.add_parser(cmd)
        p.add_argument("name")
        p.add_argument("root", type=Path, help="Private mart directory")
        if cmd == "draft":
            p.add_argument("source", type=Path)
            p.add_argument(
                "--lookup", type=Path, help="Grant study JSON with the year lookup digest"
            )
        elif cmd == "build":
            p.add_argument("source", type=Path, nargs="?", help="Local source for cache misses")
        elif cmd == "sql":
            p.add_argument("-c", "--command-text", help="Read one query here or from stdin")
    args = parser.parse_args()
    if args.command == "list":
        locks = sorted(LOCKS.glob("*.json"))
        if not locks:
            raise ValueError("No published mart versions")
        for path in locks:
            spec = read_lock(path.stem)
            print(
                path.stem,
                *(
                    f"{k}={v['rows']}"
                    for node in spec["nodes"].values()
                    for k, v in node["tables"].items()
                ),
            )
    elif args.command == "files":
        print(*files(args.name), sep="\n")
    elif args.command in {"draft", "build"}:
        build_version(args)
    elif args.command == "check":
        with open_mart(args.name, args.root, deep=True):
            print("Verified all native tables for", args.name)
    else:
        with open_mart(args.name, args.root) as db:
            query(db, args.command_text or sys.stdin.read())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, duckdb.Error) as error:
        raise SystemExit(str(error)) from None
