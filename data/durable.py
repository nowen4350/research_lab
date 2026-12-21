"""Checks shared by retained, single-part R2 objects."""

import hashlib


def hashes(data):
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "md5": hashlib.md5(data).hexdigest(),
    }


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
