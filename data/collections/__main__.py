"""Refresh, verify or rebuild the national industry, logistics and county inputs."""

import argparse
import gzip
import io
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

import duckdb
from botocore.exceptions import ClientError

from data import durable
from data.funding.sources import hashes

from .build import build, check
from .fetch import LIMIT, URLS, download

PREFIX = "keep/collections/v1/"
REVISION = "collections-v1"
CAP = 1_000_000_000_000
DEFAULT = Path(__file__).with_name("us-v1.json")


def identity(lock):
    return hashes(io.BytesIO(encode(lock)))["sha256"]


def encode(lock):
    return (json.dumps(lock, sort_keys=True, indent=2) + "\n").encode()


def validate(lock):
    if lock["format"] != 1 or lock["sources"].keys() != URLS.keys():
        raise ValueError("Wrong release format or source set")
    for name, row in lock["sources"].items():
        if (
            row["url"] != URLS[name]
            or not 0 < row["bytes"] <= LIMIT
            or not re.fullmatch("[a-f0-9]{64}", row["sha256"])
            or not re.fullmatch("[a-f0-9]{32}", row["md5"])
        ):
            raise ValueError(f"Invalid source reference for {name}")


def matches(data, row):
    if hashes(io.BytesIO(data)) != {k: row[k] for k in ("sha256", "md5", "bytes")}:
        raise ValueError("Unexpected archive content")


def install(path, data, row):
    matches(data, row)
    with ZipFile(io.BytesIO(data)) as archive:
        if not archive.namelist() or archive.testzip():
            raise ValueError("Invalid archive")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / path.name
        candidate.write_bytes(data)
        os.replace(candidate, path)


def paths(root, lock):
    validate(lock)
    return {name: root / (row["sha256"] + ".zip") for name, row in lock["sources"].items()}


def refresh(root, previous, selected):
    sources = dict(previous["sources"]) if previous else {}
    for name in selected or URLS:
        data, meta = download(name)
        row = {"url": URLS[name], **meta, **hashes(io.BytesIO(data))}
        install(root / (row["sha256"] + ".zip"), data, row)
        sources[name] = row
        print(name, row["bytes"], flush=True)
    files = paths(root, {"format": 1, "sources": sources})
    for name, path in files.items():
        matches(path.read_bytes(), sources[name])
    return {"format": 1, "sources": sources, "counts": build(files, ":memory:", "candidate")}


def inventory(store):
    pages = store.client.get_paginator("list_objects_v2").paginate(Bucket=store.bucket)
    return sum(obj["Size"] for page in pages for obj in page.get("Contents", []))


def remote(store, lock, root, action):
    files = paths(root, lock)
    if store.bucket != "research":
        raise ValueError("Expected the private research bucket")
    durable.preflight(store, PREFIX)
    receipt = gzip.compress(encode(lock), mtime=0)
    objects = [
        (PREFIX + "sha256/" + path.name, lock["sources"][name], path)
        for name, path in files.items()
    ]
    objects.append(
        (PREFIX + "releases/" + identity(lock) + ".json.gz", hashes(io.BytesIO(receipt)), None)
    )
    if action == "publish":
        projected = inventory(store) + sum(row["bytes"] for _, row, _ in objects)
        if projected >= CAP:
            raise ValueError("Research bucket could reach 1 TB")
    # Verify the receipt before restoring any files. Publish it last.
    for key, row, path in objects if action == "publish" else reversed(objects):
        args = dict(Bucket=store.bucket, Key=key)
        try:
            head = store.client.head_object(**args)
        except ClientError as exc:
            if action != "publish" or exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            data = path.read_bytes() if path else receipt
            matches(data, row)
            head = store.put_verified(
                key,
                io.BytesIO(data),
                row["bytes"],
                row["md5"],
                ContentType="application/zip" if path else "application/gzip",
                Metadata={"sha256": row["sha256"], "source-revision": REVISION},
            )
        if path is None:
            # gzip headers and compression levels can vary between Python builds.
            with store.client.get_object(**args)["Body"] as stream:
                data = stream.read(65537)
            if len(data) > 65536:
                raise ValueError("Oversized receipt")
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
                if gz.read(len(encode(lock)) + 1) != encode(lock):
                    raise ValueError("Unexpected release receipt")
            row = hashes(io.BytesIO(data))
        durable.verify_head(head, row["bytes"], row["sha256"], row["md5"], revision=REVISION)
        if action == "restore" and path:
            if path.exists():
                try:
                    matches(path.read_bytes(), row)
                    continue
                except ValueError:
                    pass  # Replace damaged private cache entries only after validation.
            with store.client.get_object(**args)["Body"] as stream:
                install(path, stream.read(row["bytes"] + 1), row)
    print("Verified", len(objects), "R2 objects", objects[-1][0])


def local(root, lock, action):
    files = paths(root, lock)
    for name, path in files.items():
        matches(path.read_bytes(), lock["sources"][name])
    release = identity(lock)
    dbpath = root / (release + "-v1.duckdb")
    if action == "build" and not dbpath.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            candidate = Path(tmp) / dbpath.name
            if build(files, candidate, release) != lock["counts"]:
                raise ValueError("Counts differ from lock")
            os.replace(candidate, dbpath)
    if action == "build":
        with duckdb.connect(str(dbpath), read_only=True) as db:
            if (
                db.execute("FROM provenance").fetchall() != [(release, 1)]
                or check(db) != lock["counts"]
            ):
                raise ValueError("Invalid cached database")
        print(dbpath)
    print(len(files), "archives", sum(p.stat().st_size for p in files.values()), "bytes", release)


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
