"""Rebuild the original US release in memory, ignoring local DuckDB caches."""

import json
import sys
from pathlib import Path

from .build import build
from .release import identity, matches, paths


def verify(root):
    lock = json.loads(Path(__file__).with_name("us-v1.json").read_bytes())
    files = paths(root, lock)
    for name, path in files.items():
        matches(path.read_bytes(), lock["sources"][name])
    counts = build(files, ":memory:", identity(lock))
    if counts != lock["counts"]:
        raise ValueError("Rebuilt counts differ from the US release")
    print(identity(lock), counts)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
