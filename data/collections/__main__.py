"""Refresh, verify or rebuild the national industry, logistics and county inputs."""

import argparse
import json
import os
from pathlib import Path

from .cache import local, refresh
from .fetch import URLS
from .release import encode, validate
from .store import remote

DEFAULT = Path(__file__).with_name("us-v1.json")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["refresh", "check", "build", "publish", "verify", "restore"]
    )
    parser.add_argument("--root", type=Path, default=Path(".local/collections"))
    parser.add_argument("--lock", type=Path, default=DEFAULT)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", nargs="+", choices=URLS)
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    if args.action == "refresh":
        if not args.out or args.out.exists():
            parser.error("refresh requires a fresh --out path")
        prior = json.loads(args.lock.read_bytes()) if args.only else None
        lock = refresh(args.root, prior, args.only)
        with args.out.open("xb") as f:
            f.write(encode(lock))
        print(lock["counts"])
        return
    if args.only or args.out:
        parser.error("--only and --out are for refresh")
    lock = json.loads(args.lock.read_bytes())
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
