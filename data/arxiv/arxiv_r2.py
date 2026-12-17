"""Publish, verify or restore arXiv metadata in a private bucket. Dry run by default."""

import argparse
import json
import sys
from pathlib import Path

from arxiv_catalog import GROUPS, LAYOUT, check, fingerprint
from arxiv_source import PIN, digest, verify
from botocore.exceptions import BotoCoreError, ClientError

ALLOWED = {f"{group}.parquet" for group in GROUPS | {"other"}}


def inventory(folder, release=PIN):
    archive = folder / f"arxiv-{release.version}.zip"
    catalog = folder / f"catalog-{release.version}"
    verify(archive, release)
    manifest = check(catalog, release)
    if manifest["source"] != release.url or fingerprint(archive) != manifest["archive"]:
        raise ValueError("The catalog was built from a different archive")
    if not manifest["parts"].keys() <= ALLOWED:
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


def restore_catalog(store, folder, reference, release=PIN):
    """Restore only pinned Parquet. Retain verified parts across interruptions."""
    manifest = json.loads(reference)
    parts = manifest["parts"]
    if (
        not parts
        or not parts.keys() <= ALLOWED
        or manifest["layout"] != LAYOUT
        or manifest["version"] != release.version
        or manifest["source"] != release.url
    ):
        raise ValueError("Unexpected catalog reference")
    dest = folder / f"catalog-{release.version}"
    if dest.exists():
        if check(dest, release) != manifest:
            raise ValueError("Existing catalog differs from the pinned release")
        return {"downloaded": 0, "bytes": 0, "papers": manifest["summary"]["papers"]}

    prefix = f"arxiv/v{LAYOUT}/kaggle-{release.version}/"
    response = store.client.get_object(Bucket=store.bucket, Key=prefix + "manifest.json")
    with response["Body"] as stream:
        if stream.read(len(reference) + 1) != reference:
            raise ValueError("Remote manifest differs from the pinned release")

    stage = folder / f".{dest.name}.incomplete"
    stage.mkdir(mode=0o700, parents=True, exist_ok=True)
    expected = set(parts) | {"manifest.json"}
    if stage.is_symlink() or any(p.is_symlink() or p.name not in expected for p in stage.iterdir()):
        raise ValueError("Unexpected staging files")
    count = size = 0
    for name, part in parts.items():
        if store.get_verified(prefix + name, stage / name, part["bytes"], part["sha256"]):
            count += 1
            size += part["bytes"]
    index = stage / "manifest.json"
    if not index.exists():
        with index.open("xb") as out:
            out.write(reference)
    if check(stage, release) != manifest:
        raise ValueError("Restored catalog differs from the pinned release")
    stage.rename(dest)
    return {"downloaded": count, "bytes": size, "papers": manifest["summary"]["papers"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true")
    action.add_argument("--verify", action="store_true")
    action.add_argument("--restore-catalog", action="store_true")
    args = parser.parse_args()
    if not args.restore_catalog:
        paths = inventory(args.folder)
        print(len(paths), "files,", sum(path.stat().st_size for path in paths), "bytes", flush=True)
        if not (args.publish or args.verify):
            return

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pubmed"))
    from warehouse.storage import R2, safe_error

    try:
        if args.restore_catalog:
            reference = Path(__file__).with_name(f"release-{PIN.version}.json").read_bytes()
            result = restore_catalog(R2(), args.folder, reference)
        else:
            result = publish(R2(), paths, PIN.version, check_only=args.verify)
    except (BotoCoreError, ClientError) as exc:
        parser.error(safe_error(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
