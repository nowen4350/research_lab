"""What is actually listed at a named revision? No execution or downloading of weights."""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

# Hand classifications from review. Check for drift, never infer new rights from a tag.
# Thresholds are aggregate USD over twelve consecutive months, strictly exceeded.
REVIEW = {
    "deep": ("mit", "MIT License", "MIT License", None, "MIT"),
    "kimi": ("other", "Modified MIT License", "20 million US dollars", 20, "separate agreement"),
    "qwen": ("apache-2.0", "Apache License", "US$50,000,000", 50, "separate license"),
    "glm": ("mit", "license: mit", "1 billion US dollars", 1000, "security review"),
}


def catalog(doc):
    entries = {row["rfilename"]: row for row in doc["siblings"]}
    if len(entries) != len(doc["siblings"]) or not entries:
        raise ValueError("Invalid file manifest")
    return entries


def verify_blob(data, record):
    if "lfs" in record:
        matches = record["lfs"]["sha256"] == hashlib.sha256(data).hexdigest() and record["lfs"][
            "size"
        ] == len(data)
    else:
        git = f"blob {len(data)}\0".encode() + data
        matches = hashlib.sha1(git, usedforsecurity=False).hexdigest() == record["blobId"]
    if len(data) != record["size"] or not matches:
        raise ValueError("Downloaded file disagrees with manifest")


def storage(entries, index):
    rows = {k: v for k, v in entries.items() if k.endswith(".safetensors")}
    tensors = index["weight_map"]
    if not rows or set(rows) != set(tensors.values()):
        raise ValueError("Shard set mismatch")
    seen = set()
    total = 0
    for r in rows.values():
        f = r["lfs"]
        digest = f["sha256"]
        if not re.fullmatch(r"[a-f0-9]{64}", digest) or digest in seen:
            raise ValueError("Missing or repeated shard digest")
        if f["size"] != r["size"] or f["size"] <= 0:
            raise ValueError("Size mismatch")
        seen.add(digest)
        total += f["size"]
    size = index["metadata"]["total_size"]
    if size != int(size) or not 0 < size <= total:
        raise ValueError("Impossible index size")
    return {
        "shards": len(rows),
        "listed_bytes": total,
        "tensor_entries": len(tensors),
        "index_data_bytes": int(size),
    }


def model(root: Path, key):
    def read(suffix):
        return (root / (key + suffix)).read_bytes()

    doc = json.loads(read("-current.json"))
    entries = catalog(doc)
    if any(doc[k] is not False for k in ("private", "disabled", "gated")):
        raise ValueError("Restricted repository")
    log = json.loads(read("-log.json"))
    if log[0]["id"] != doc["sha"]:
        raise ValueError("Moving revision")
    suffix = "-index-large.json" if key in {"kimi", "glm"} else "-index.json"
    files = {
        "LICENSE": "-license",
        "README.md": "-readme",
        "config.json": "-config.json",
        "model.safetensors.index.json": suffix,
    }
    for name, kind in files.items():
        verify_blob(read(kind), entries[name])
    amounts = storage(entries, json.loads(read(suffix)))
    older = json.loads(read("-old.json"))
    tag, old_token, new_token, gate, action = REVIEW[key]
    comparison = read("-old-readme" if key == "glm" else "-old-license").decode()
    current = " ".join(read("-license").decode().split())
    if (
        old_token not in comparison
        or new_token not in current
        or action not in current
        or "license:" + tag not in older["tags"]
        or older["author"] != doc["author"]
        or older["createdAt"] >= doc["createdAt"]
    ):
        raise ValueError("Re-review terms and history")
    result = {
        "repository": doc["id"],
        "revision": doc["sha"],
        "commit": log[0]["date"],
        "files": len(entries),
        **amounts,
        "earlier_repository": older["id"],
        "earlier_revision": older["sha"],
        "earlier_tag": tag,
        "reviewed_term": action,
        "specified_business_threshold_million_usd": gate,
    }
    if key == "glm":
        prior = json.loads(read("-previous.json"))
        before = catalog(prior)
        license_bytes = read("-previous")
        verify_blob(license_bytes, before["LICENSE"])
        changed = {k for k in before.keys() | entries.keys() if before.get(k) != entries.get(k)}
        adjusted = (
            license_bytes.decode()
            .replace("10 billion", "1 billion")
            .replace("100亿美元", "10亿美元")
        )
        if (
            changed != {"LICENSE"}
            or len(log) != 2
            or log[1]["id"] != prior["sha"]
            or prior["id"] != doc["id"]
            or adjusted != read("-license").decode()
            or adjusted == license_bytes.decode()
        ):
            raise ValueError("Unexpected revision differences")
        t0 = datetime.fromisoformat(log[1]["date"])
        t1 = datetime.fromisoformat(log[0]["date"])
        result["same_repository_change"] = {
            "from": prior["sha"],
            "initial_commit": log[1]["date"],
            "elapsed_s": int((t1 - t0).total_seconds()),
            "changed": sorted(changed),
            "unchanged": len(entries) - len(changed),
            "earlier_threshold_million_usd": 10000,
        }
    return result


def collect(root):
    return {key: model(root, key) for key in REVIEW}
