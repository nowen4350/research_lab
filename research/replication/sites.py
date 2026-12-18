# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["pyreadr==0.5.4"]
# ///
"""Split the pinned Many Labs 2 table. Only this opt-in step needs an R data reader."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from archive_pin import digest as digest
    from archive_pin import pinned, save
finally:
    sys.path.pop(0)

SOURCE = (
    "https://raw.githubusercontent.com/wwiecek/BEAR/"
    "68dd24f6066ef0c87597333e6e26f2b7a08e07a3/replications/data/ManyLabs2.rds"
)
DIGEST = "45569e8d79c9a41d65b5bddbefc9e7d4da38fd01cf493372d6a1dc005dec97d5"
FAMILIES = [
    "amity",
    "aus",
    "cas",
    "elte",
    "mturk",
    "munich",
    "ntnu",
    "occid",
    "ouhk",
    "psu",
    "seznam",
    "tamu",
    "tilburg",
    "ubc",
]
# Estimates, families, minimum and maximum number of observations per analysis.
COVERAGE = {"pilot": (378, 25, 11, 16), "packet": (355, 25, 10, 14), "test": (722, 48, 17, 31)}
ROOT = Path(".local/replication")


def role(family):
    bucket = hashlib.sha256(f"ml2/1/{family}".encode()).digest()[0] % 4
    return ("pilot", "packet", "test", "test")[bucket]


def split(rows):
    """Keep the alphabetically first sample within a family, irrespective of its value."""
    pairs, unique, slates = set(), {}, {}
    for task, sample, measure, value in rows:
        if not task or (task, sample) in pairs:
            raise ValueError("Missing identifier or duplicate comparison and sample")
        pairs.add((task, sample))
        if measure != "r" or not -1 <= value <= 1:
            raise ValueError("Expected a correlation in [-1, 1]")
        code, _, filename = sample.partition(" | ")
        match = re.search(r"Slate_?([12])_", filename, re.I)
        if not code or not match:
            raise ValueError("Missing source or slate")
        slate = int(match[1])
        if slates.setdefault(task, slate) != slate:
            raise ValueError("A comparison changed slate")
        code = code.lower()
        family = next((s for s in FAMILIES if code.startswith(s)), code)
        key = (task, family)
        if key not in unique or sample < unique[key][0]:
            unique[key] = sample, abs(value) >= 0.10
    panels = {name: [] for name in COVERAGE}
    for (task, family), (_, hit) in sorted(unique.items()):
        panels[role(family)].append([task, slates[task], family, hit])
    return panels


def check(rows, name):
    """Validate a single role without touching either of the other files."""
    counts, slates, pairs = Counter(), {}, set()
    for task, slate, family, hit in rows:
        if not task or type(hit) is not bool or not family or role(family) != name:
            raise ValueError("Invalid observation or family in the wrong partition")
        if (task, family) in pairs or slates.setdefault(task, slate) != slate:
            raise ValueError("Repeated family or inconsistent slate")
        pairs.add((task, family))
        counts[task] += 1
    if Counter(slates.values()) != {1: 13, 2: 15}:
        raise ValueError("Unexpected coverage across slates")
    coverage = len(rows), len({f for _, f in pairs}), min(counts.values()), max(counts.values())
    if coverage != COVERAGE[name]:
        raise ValueError(f"Unexpected {name} counts {coverage}")


def prepare(root, download):
    import pyreadr

    path = pinned(root / "ManyLabs2.rds", SOURCE, DIGEST, download=download)
    frame = pyreadr.read_r(str(path))[None][["metaid", "studyid", "measure", "b"]]
    if len(frame) != 1592 or frame["studyid"].nunique() != 128:
        raise ValueError("Unexpected number of site results or samples")
    panels = split(frame.itertuples(index=False, name=None))
    for name, rows in panels.items():
        check(rows, name)
        save(root / f"{name}.jsonl", "".join(json.dumps(row) + "\n" for row in rows).encode())
        print(f"{name}: {len(rows)} estimates, {COVERAGE[name][1]} source families")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--download", action="store_true", help="Fetch the pinned source if absent")
    options = parser.parse_args()
    prepare(options.root, options.download)
