"""Choose ten films for each reader before opening any second reads or panel scores."""

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from archive_pin import digest, pinned
finally:
    sys.path.pop(0)

SOURCE = "https://osf.io/download/g9rxd/"
SHA256 = "dc510cb01da6d1eaf00f12d73d987867a6985381b5abe0446eeda4ed3e52f0a9"
ROOT = HERE.parents[1] / ".local/second-read"
FINDING = "2_airspace_opacity"
BUDGET = 10
type Key = tuple[str, int]


@dataclass(frozen=True)
class First:
    reader: str
    film: int
    history: bool
    human: Decimal
    ai: Decimal

    @property
    def key(self) -> Key:
        return self.reader, self.film


def connect(root: Path, *, download=False):
    path = pinned(root / "data_public.txt.gz", SOURCE, SHA256, download=download, limit=36_192_277)
    db = duckdb.connect(":memory:", config={"threads": 2, "memory_limit": "700MB"})
    db.read_csv(str(path), delimiter="\t", header=True, na_values=["NA", ""]).create_view("reads")
    return db


def first_reads(db):
    # Read the scores as text to keep exact ties when computing decimal distances.
    raw = db.execute(
        """
        SELECT uid_clean, patient_id, with_ch, probability::VARCHAR, alg_pred::VARCHAR
        FROM reads WHERE design = 3 AND NOT with_ai AND pathology = ?
        AND visible AND round BETWEEN 1 AND 50 ORDER BY uid_clean, patient_id
        """,
        [FINDING],
    ).fetchall()
    rows = [First(r, f, h, Decimal(p), Decimal(a)) for r, f, h, p, a in raw]
    groups = defaultdict(list)
    for row in rows:
        groups[row.reader].append(row)
    if len(groups) != 35 or len({r.film for r in rows}) != 322:
        raise ValueError("Unexpected readers or films")
    for block in groups.values():
        if (
            len(block) != 50
            or len({r.film for r in block}) != 50
            or sum(r.history for r in block) != 25
        ):
            raise ValueError("Need 50 distinct films, 25 with history, per reader")
    return rows


def tie(key: Key) -> str:
    return digest(json.dumps(["second-read-v1", *key]).encode())


def choices(rows: list[First], budget: int) -> dict[str, set[Key]]:
    if not rows or type(budget) is not int or budget < 0:
        raise ValueError("Need first reads and a nonnegative budget")
    groups = defaultdict(list)
    for row in rows:
        if not (0 <= row.human <= 1 and 0 <= row.ai <= 1):
            raise ValueError("Scores outside the unit interval")
        groups[row.reader].append(row)
    selected = {"gap": set(), "uncertainty": set()}
    for block in groups.values():
        if len({r.film for r in block}) != len(block) or len(block) < budget:
            raise ValueError("Duplicate films or too few for the requested budget")
        # Ascending sort, with larger discrepancies and smaller distances first.
        by_gap = sorted(block, key=lambda r: (-abs(r.human - r.ai), tie(r.key)))
        by_uncertainty = sorted(block, key=lambda r: (abs(r.human - Decimal("0.5")), tie(r.key)))
        selected["gap"].update(r.key for r in by_gap[:budget])
        selected["uncertainty"].update(r.key for r in by_uncertainty[:budget])
    return selected


def commit(rows, selected):
    # Only the digest leaves memory. Do not publish selections or reader IDs.
    private = {name: sorted(keys) for name, keys in selected.items()}
    return {
        "input_sha256": SHA256,
        "protocol_sha256": digest((HERE / "protocol.md").read_bytes()),
        "selections_sha256": digest(json.dumps(private, sort_keys=True).encode()),
        "finding": FINDING,
        "reads": len(rows),
        "readers": len({r.reader for r in rows}),
        "films": len({r.film for r in rows}),
        "budget_per_reader": BUDGET,
        "counts": {name: len(keys) for name, keys in selected.items()},
    }


def freeze(db, *, verify=True):
    rows = first_reads(db)
    selected = choices(rows, BUDGET)
    manifest = commit(rows, selected)
    if verify and manifest != json.loads((HERE / "lock.json").read_bytes()):
        raise ValueError("Selections or protocol differ from the original commitment")
    return rows, selected, manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--download", action="store_true", help="Fetch the pinned OSF release")
    parser.add_argument("--check", action="store_true", help="Verify the public commitment")
    args = parser.parse_args()
    with connect(args.root, download=args.download) as db:
        _, _, manifest = freeze(db, verify=args.check)
    print(json.dumps(manifest, indent=2))
