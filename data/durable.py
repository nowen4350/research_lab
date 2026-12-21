"""Checks shared by retained, single-part R2 objects."""

import hashlib


def hashes(stream):
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    while chunk := stream.read(4 * 1024**2):
        size += len(chunk)
        sha.update(chunk)
        md5.update(chunk)
    return {"bytes": size, "sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def preflight(store, prefix):
    """Require the retention namespace and reject overlapping expiration rules."""
    if not prefix.startswith("keep/") or not prefix.endswith("/"):
        raise ValueError("Expected a folder under keep/")
    config = store.client.get_bucket_lifecycle_configuration(Bucket=store.bucket)
    for rule in config["Rules"]:
        if rule.get("Status") != "Enabled" or "Expiration" not in rule:
            continue
        f = rule.get("Filter", {"Prefix": rule.get("Prefix", "")})
        match = f.get("Prefix", f.get("And", {}).get("Prefix", ""))
        if prefix.startswith(match) or match.startswith(prefix):
            raise ValueError("An expiration rule overlaps the durable release")


def verify_head(h, size, sha, md5, *, revision):
    if (
        h["ContentLength"] != size
        or h["ETag"].strip('"') != md5
        or h["Metadata"].get("sha256") != sha
        or h["Metadata"].get("source-revision") != revision
        or h.get("Expiration")
        or h.get("ResponseMetadata", {}).get("HTTPHeaders", {}).get("x-amz-expiration")
    ):
        raise ValueError("Unexpected object content, source or expiration")
