"""Publish a complete, versioned metadata release in a private bucket. Dry run by default."""

import argparse
import json
import sys
from pathlib import Path

from arxiv_catalog import GROUPS, LAYOUT, check, fingerprint
from arxiv_source import PIN, digest, verify
from botocore.exceptions import ClientError


def inventory(folder, release=PIN):
    archive = folder / f"arxiv-{release.version}.zip"
    catalog = folder / f"catalog-{release.version}"
    verify(archive, release)
    manifest = check(catalog, release)
    if manifest["source"] != release.url or fingerprint(archive) != manifest["archive"]:
        raise ValueError("The catalog was built from a different archive")
    allowed = {f"{group}.parquet" for group in GROUPS | {"other"}}
    if not manifest["parts"].keys() <= allowed:
        raise ValueError("Unexpected catalog artifact")
    paths = [archive, *(catalog / key for key in sorted(manifest["parts"]))]
    # Readers only recognize a release once its manifest exists.
    paths.append(catalog / "manifest.json")
    return paths


def head(store, key):
    try:
        return store.client.head_object(Bucket=store.bucket, Key=key)
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
            return None
        raise


def publish(store, paths, version, *, check_only=False):
    prefix = f"arxiv/v{LAYOUT}/kaggle-{version}/"
    rules = store.client.get_bucket_lifecycle_configuration(Bucket=store.bucket)
    for rule in rules["Rules"]:
        if rule.get("Status") != "Enabled" or "Expiration" not in rule:
            continue
        scope = rule.get("Filter", {"Prefix": rule.get("Prefix", "")})
        match = scope.get("Prefix", scope.get("And", {}).get("Prefix", ""))
        if any((prefix + file.name).startswith(match) for file in paths):
            raise ValueError("An expiration rule covers this release")
    pending = []
    for path in paths:
        key = prefix + path.name
        size, md5, sha = path.stat().st_size, digest(path, "md5"), digest(path)
        current = head(store, key)
        if current is None:
            if check_only:
                raise ValueError(f"Missing object {key}")
            pending.append((key, path, size, md5, sha))
        elif (
            current["ContentLength"] != size
            or current["ETag"].strip('"') != md5
            or current["Metadata"].get("sha256") != sha
        ):
            raise ValueError(f"Existing content differs at {key}")
    if pending and pending[-1][1].name != "manifest.json":
        raise ValueError("A published release has missing parts")
    for key, path, size, md5, sha in pending:
        with path.open("rb") as stream:
            result = store.put_verified(
                key, stream, size, md5, Metadata={"sha256": sha, "source-version": str(version)}
            )
        if result["Metadata"].get("sha256") != sha:
            raise ValueError(f"Object metadata differs for {key}")
        print("Verified", key, size, flush=True)
    key = prefix + "manifest.json"
    response = store.client.get_object(Bucket=store.bucket, Key=key)
    with response["Body"] as src:
        if src.read() != paths[-1].read_bytes():
            raise ValueError("The published manifest differs from the local one")
    return {"prefix": prefix, "objects": len(paths), "created": len(pending)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true")
    action.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    paths = inventory(args.folder)
    print(len(paths), "files,", sum(path.stat().st_size for path in paths), "bytes", flush=True)
    if args.publish or args.verify:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pubmed"))
        from warehouse.storage import R2

        print(json.dumps(publish(R2(), paths, PIN.version, check_only=args.verify)))


if __name__ == "__main__":
    main()
