"""Verify the private source bytes and compare only public aggregates."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def archive(root, name, manifest="grid-files.json"):
    item = read(manifest)[name]
    if not item["url"].startswith("https://") or Path(name).name != name:
        raise ValueError("Unexpected provenance")
    path = root / "datacenters" / "raw" / name
    if path.stat().st_size != item["bytes"] or digest(path) != item["sha256"]:
        raise ValueError(f"Changed input {name}")
    return path


def report(result, target, show):
    if not result:
        raise ValueError(f"No results for {target}")
    if show:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    elif result != read(target):
        raise ValueError(f"Mismatch in {target}")
    else:
        print(f"Reproduced {target}")
