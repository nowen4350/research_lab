"""Verify, restore and publish compressed collections in the private bucket."""

import gzip
import io

from botocore.exceptions import ClientError

from data import durable
from data.funding.sources import hashes

from .release import encode, identity, install, matches, paths

PREFIX = "keep/collections/v1/"
REVISION = "collections-v1"
CAP = 1_000_000_000_000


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
