"""Pin-ready input ledger. All paths are relative to the lab's private root."""

import hashlib
import json
import re
from pathlib import Path

from soy_routes import require

HERE = Path(__file__).parent
FOLDER = "soy-trade/v1"
PRIVATE = Path(".local") / FOLDER


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def render(value):
    """One row per quantitative array, keyed groups on separate lines."""

    def show(node, indent=""):
        if not isinstance(node, dict) or not node:
            return json.dumps(node, ensure_ascii=False, allow_nan=False)
        pad = indent + "  "
        fields = [
            pad + json.dumps(k, ensure_ascii=False) + ": " + show(v, pad) for k, v in node.items()
        ]
        return "{\n" + ",\n".join(fields) + "\n" + indent + "}"

    return (show(value) + "\n").encode()


def manifest(group):
    path = HERE / f"soy-{group}-inputs.json"
    data = json.loads(path.read_bytes())["documents"]
    require(bool(data), "Empty source group")
    for name, meta in data.items():
        require(re.fullmatch(r"[A-Za-z0-9][a-zA-Z0-9_.-]*", name), "Unsafe source name")
        require(meta["bytes"] > 0 and re.fullmatch("[0-9a-f]{64}", meta["sha256"]), "Metadata")
        require(meta["url"].startswith("https://"), "Source link")
    return data


def verify(folder, docs):
    require(bool(docs), "No inputs")
    for name, meta in sorted(docs.items()):
        require(Path(name).name == name, "Invalid path")
        p = folder / name
        require(p.stat().st_size == meta["bytes"] and sha(p) == meta["sha256"], f"Changed {name}")


def compare(group, result):
    out = HERE / f"soy-{group}.json"
    require(render(result) == out.read_bytes(), f"Changed {group} results")
    print(group, sha(out))
