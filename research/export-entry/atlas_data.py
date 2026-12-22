"""Open a pinned Atlas collection read-only, from this checkout or a supplied directory."""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
try:
    from data import marts
    from data.collections import cache, release
finally:
    sys.path.pop(0)

INPUTS = {
    "atlas-v1": "9ff61c0987b1063221dfc078e8657d929b3e708ce848af511c5ac21ce12c0f98",
    "atlas-bilateral-v1": "f8542d3c07d9bdc00d09ebd4371024f1495d8bba88b737c170f3fa4ff08132af",
}


def attach(db, group):
    """Verify the named release and its cached database, then expose it as base."""
    lock = json.loads((ROOT / f"data/collections/{group}.json").read_bytes())
    if release.identity(lock) != INPUTS[group]:
        raise ValueError(f"Changed {group} release")
    # A relative directory starts at the repository. An absolute one replaces it.
    root = ROOT / os.environ.get("ATLAS_COLLECTIONS", ".local/collections")
    marts.attach(db, cache.database(root, lock), "base")
