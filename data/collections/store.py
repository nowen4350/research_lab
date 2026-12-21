"""Verify, restore and publish compressed collections in the private bucket."""

import gzip
import io
import tempfile
from pathlib import Path

from botocore.exceptions import ClientError

from data import durable
from data.durable import hashes

from .release import check_file, copy_stream, encode, identity, paths

PREFIX = "keep/collections/v1/"
REVISION = "collections-v1"
CAP = 1_000_000_000_000


def inventory(store):
    pages = store.client.get_paginator("list_objects_v2").paginate(Bucket=store.bucket)
    return sum(obj["Size"] for page in pages for obj in page.get("Contents", []))


def ensure(store, key, row, path, receipt):
    args = dict(Bucket=store.bucket, Key=key)
    try:
        return store.client.head_object(**args)
    except ClientError as exc:
        if receipt is None or exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
    if path:
        check_file(path, row)
    with path.open("rb") if path else io.BytesIO(receipt) as stream:
        return store.put_verified(
            key,
            stream,
            row["bytes"],
            row["md5"],
            ContentType="application/zip" if path else "application/gzip",
            Metadata={"sha256": row["sha256"], "source-revision": REVISION},
        )


def read(store, key, limit):
    with store.client.get_object(Bucket=store.bucket, Key=key)["Body"] as stream:
        return stream.read(limit + 1)


def verify_receipt(store, key, expected):
    # gzip headers and compression levels can vary between Python builds.
    data = read(store, key, 65536)
    if len(data) > 65536:
        raise ValueError("Oversized receipt")
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
        if gz.read(len(expected) + 1) != expected:
            raise ValueError("Unexpected release receipt")
    return hashes(data)


def restore(store, key, row, path):
    if path.exists():
        try:
            check_file(path, row)
            return
        except ValueError:
            pass  # Replace damaged private cache entries only after validation.
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        candidate = Path(temp) / path.name
        with store.client.get_object(Bucket=store.bucket, Key=key)["Body"] as stream:
            copy_stream(stream, candidate, row["bytes"])
        check_file(candidate, row)
        candidate.replace(path)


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
    objects.append((PREFIX + "releases/" + identity(lock) + ".json.gz", hashes(receipt), None))
    if action == "publish":
        projected = inventory(store) + sum(row["bytes"] for _, row, _ in objects)
        if projected >= CAP:
            raise ValueError("Research bucket could reach 1 TB")
    # Verify the receipt before restoring any files. Publish it last.
    for key, row, path in objects if action == "publish" else reversed(objects):
        head = ensure(store, key, row, path, receipt if action == "publish" else None)
        if path is None:
            row = verify_receipt(store, key, encode(lock))
        durable.verify_head(head, row["bytes"], row["sha256"], row["md5"], revision=REVISION)
        if action == "restore" and path:
            restore(store, key, row, path)
    print("Verified", len(objects), "R2 objects", objects[-1][0])
