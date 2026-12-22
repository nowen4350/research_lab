"""Rebuild the original US release in memory, ignoring local DuckDB caches."""

import json
import sys
from pathlib import Path

from .build import build
from .cache import verified_files
from .release import identity


def verify(root):
    lock = json.loads(Path(__file__).with_name("us-v1.json").read_bytes())
    files = verified_files(root, lock)
    counts = build(files, ":memory:", identity(lock))
    if counts != lock["counts"]:
        raise ValueError("Rebuilt counts differ from the US release")
    print(identity(lock), counts)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
