"""Refresh, verify or rebuild the national industry, logistics and county inputs."""

import argparse
import json
import os
from pathlib import Path

from .cache import local, refresh, subset
from .catalog import DEFAULT_GROUP, GROUPS
from .release import encode, validate
from .store import remote

DEFAULT = Path(__file__).with_name("us-v1.json")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["list", "subset", "refresh", "check", "build", "publish", "verify", "restore"],
    )
    parser.add_argument("--root", type=Path, default=Path(".local/collections"))
    parser.add_argument("--lock", type=Path, default=None)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--collection", choices=GROUPS)
    args = parser.parse_args()
    lock_path = args.lock or DEFAULT
    if args.action == "list":
        for group, catalog in GROUPS.items():
            for key, source in catalog.items():
                print(
                    group, key, source.transport, source.reader, ",".join(source.checks), source.url
                )
        return
    args.root.mkdir(parents=True, exist_ok=True)
    if args.action in {"refresh", "subset"}:
        if not args.out or args.out.exists():
            parser.error(f"{args.action} requires a fresh --out path")
        if args.action == "subset":
            if not args.collection or args.only:
                parser.error("subset needs --collection and does not support --only")
            lock = subset(args.root, json.loads(lock_path.read_bytes()), args.collection)
        else:
            use_prior = args.only or args.lock or args.collection in (None, DEFAULT_GROUP)
            prior = json.loads(lock_path.read_bytes()) if use_prior else None
            lock = refresh(args.root, prior, args.only, args.collection)
        with args.out.open("xb") as f:
            f.write(encode(lock))
        print(lock["counts"])
        return
    if args.only or args.out or args.collection:
        parser.error("--collection, --only and --out are for refresh or subset")
    lock = json.loads(lock_path.read_bytes())
    validate(lock)
    if args.action in ("publish", "verify", "restore"):
        from data.pubmed.warehouse.storage import R2

        if args.action == "publish":
            local(args.root, lock, "build")
        remote(R2(), lock, args.root, args.action)
    if args.action in ("restore", "check", "build"):
        local(args.root, lock, args.action)


if __name__ == "__main__":
    main()
