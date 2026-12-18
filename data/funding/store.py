"""Retain compressed sources once and commit the exact funding release last."""

import argparse
import io
import json
import os
import shutil
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError

from data import durable
from data.funding import sources

PREFIX = "keep/usaspending/v1/"
REVISION = "funding-zip-v1"
LIMIT = 25_000_000_000


def blob(row):
    return PREFIX + "sha256/" + row["sha256"] + ".zip"


def receipt(lock):
    return PREFIX + "releases/" + sources.identity(lock) + ".json"


def check(head, row):
    durable.verify_head(head, row["bytes"], row["sha256"], row["md5"], revision=REVISION)


def present(store, key, row):
    try:
        check(store.client.head_object(Bucket=store.bucket, Key=key), row)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        return False
    return True


def put(store, key, stream, row):
    head = store.put_verified(
        key,
        stream,
        row["bytes"],
        row["md5"],
        ContentType="application/zip" if key.endswith(".zip") else "application/json",
        Metadata={"sha256": row["sha256"], "source-revision": REVISION},
    )
    check(head, row)


def verify(store, lock):
    """Check the committed receipt and every object without re-downloading the ZIPs."""
    data = sources.encode(lock)
    durable.preflight(store, PREFIX)
    obj = store.client.get_object(Bucket=store.bucket, Key=receipt(lock))
    with obj["Body"] as stream:
        check(obj, sources.hashes(io.BytesIO(data)))
        if stream.read(len(data) + 1) != data:
            raise ValueError("Funding receipt differs from the pinned release")
    for row in lock["sources"].values():
        if not present(store, blob(row), row):
            raise ValueError("Committed release has a missing ZIP")


def stage(store, lock, folder):
    """A staged subset is resumable. Only publish() writes a release receipt."""
    data = sources.encode(lock)
    if len(data) + sum(x["bytes"] for x in lock["sources"].values()) > LIMIT:
        raise ValueError("Funding release exceeds the storage limit")
    durable.preflight(store, PREFIX)
    for name, row in lock["sources"].items():
        if not present(store, blob(row), row):
            path = folder / name
            sources.checked(path, row)
            with path.open("rb") as stream:
                put(store, blob(row), stream, row)
            print(f"Stored {name}", flush=True)


def publish(store, lock, folder):
    data = sources.encode(lock)
    meta = sources.hashes(io.BytesIO(data))
    durable.preflight(store, PREFIX)
    if not present(store, receipt(lock), meta):
        stage(store, lock, folder)
        durable.preflight(store, PREFIX)
        put(store, receipt(lock), io.BytesIO(data), meta)
    verify(store, lock)


def restore(store, lock, folder):
    verify(store, lock)

    def fetch(path, row):
        obj = store.client.get_object(Bucket=store.bucket, Key=blob(row))
        with obj["Body"] as source, path.open("xb") as output:
            check(obj, row)
            shutil.copyfileobj(source, output, 4 * 1024**2)

    sources.acquire(lock, folder, fetch)


def main():
    from data.pubmed.warehouse.storage import R2, safe_error

    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--verify", action="store_true")
    action.add_argument("--publish", type=Path)
    action.add_argument("--restore", type=Path)
    args = parser.parse_args()
    lock = sources.validate(json.loads(args.manifest.read_bytes()))
    store = R2()
    try:
        if args.publish:
            publish(store, lock, args.publish)
        elif args.restore:
            restore(store, lock, args.restore)
        else:
            verify(store, lock)
    except (BotoCoreError, ClientError) as error:
        parser.error(safe_error(error))
    print(receipt(lock), len(lock["sources"]), "verified ZIPs")


if __name__ == "__main__":
    main()
