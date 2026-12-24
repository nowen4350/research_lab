"""Small common checks for the studies in this directory."""

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(HERE.parents[1]))
try:
    from data.evidence import (
        anchors,
        archived,
        read,
    )
    from data.evidence import html_text as html_text
    from data.evidence import normalized as normalized
finally:
    sys.path.pop(0)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def documents(group, root=None):
    records = read(HERE / f"{group}-files.json")["documents"]
    require(records, "no source records")
    paths = {}
    for key, rec in records.items():
        require(
            rec["url"].startswith(("https://", "http://"))
            and len(rec["sha256"]) == 64
            and rec["bytes"] > 0
            and rec["checks"],
            f"incomplete source {key}",
        )
        if root is not None:
            path = archived(root / group, key, rec)
            anchors(path, rec)
            paths[key] = path
    if root is not None:
        print(
            f"{group}: verified {len(paths)} sources "
            f"and {sum(len(v['checks']) for v in records.values())} anchors"
        )
    return paths if root is not None else records


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
