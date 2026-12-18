"""Check the complete private ranking file. Emit only counts, provenance and digests."""

import argparse
import hashlib
import json
from pathlib import Path

from materials import load, pins

HERE = Path(__file__).resolve().parent
POLICIES = ("summary", "question", "wrong", "citations")


def validate(rows, cases, eligible):
    if len(rows) != len(cases) or not rows:
        raise ValueError("Wrong number of case predictions")
    seen = set()
    for row in rows:
        key = row["year"], row["topic"]
        if key not in cases or key in seen:
            raise ValueError("Unknown or repeated topic")
        seen.add(key)
        kind, _, dx = cases[key]
        orders = row["orders"]
        expected = set(POLICIES) | ({"context"} if dx else set())
        if row["kind"] != kind or set(orders) != expected:
            raise ValueError("Unexpected question or prediction arms")
        for method, ids in orders.items():
            if (
                not 5 <= len(ids) <= 100
                or len(set(ids)) != len(ids)
                or any(type(p) is not int or p not in eligible for p in ids)
            ):
                raise ValueError("Invalid ranked list")
            if method != "context" and set(ids) != set(orders["summary"]):
                raise ValueError("Reranking changed the candidate set")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect(inputs, predictions, *, transfer=False):
    ids, cases = load(inputs, transfer=transfer)
    raw = predictions.read_bytes()
    data = json.loads(raw)
    if data["inputs"] != pins(transfer):
        raise ValueError("Input release changed")
    rows = data["results"]
    eligible = set(map(int, ids))
    withheld = data["unavailable"]
    available = eligible.difference(withheld)
    validate(rows, cases, available)
    counts = data["coverage"]
    fields = ("unmatched", "ambiguous", "flagged", "blank", "indexed")
    if (
        counts["eligible"] != len(ids)
        or len(available) != counts["indexed"]
        or len(available) + len(withheld) != len(ids)
        or sum(counts[k] for k in fields) != len(ids)
        or any(type(v) is not int or v < 0 for v in counts.values())
        or counts["title_only"] + counts["abstract_only"] > counts["indexed"]
        or not counts["indexed"]
    ):
        raise ValueError("Invalid coverage counts")
    receipt = {
        "snapshot": data["snapshot"],
        "coverage": counts,
        "software": {k: data[k] for k in ("duckdb", "sqlite")},
        "input_sha256": pins(transfer),
        "predictions_sha256": digest(raw),
        "cases": len(rows),
        "ranked_lists": sum(len(r["orders"]) for r in rows),
        "lookup_cases": sum("context" in r["orders"] for r in rows),
        "distinct_candidates": len({p for r in rows for ids in r["orders"].values() for p in ids}),
    }
    if transfer:
        require_same_index(receipt)
    return rows, receipt, available


def require_same_index(receipt):
    base = json.loads((HERE / "commitment.json").read_text())
    if (
        any(receipt[k] != base[k] for k in ("coverage", "snapshot", "software"))
        or not base["input_sha256"].items() <= receipt["input_sha256"].items()
    ):
        raise ValueError("Transfer test requires the original index and software")


def frozen(inputs, predictions, *, transfer=False):
    rows, receipt, available = inspect(inputs, predictions, transfer=transfer)
    filename = "transfer-commitment.json" if transfer else "commitment.json"
    expected = json.loads((HERE / filename).read_text())
    if receipt != expected:
        raise ValueError("Rankings or provenance differ from the committed run")
    return rows, available


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument(
        "--transfer", action="store_true", help="verify the new run against the original index"
    )
    args = parser.parse_args()
    _, receipt, _ = inspect(args.inputs, args.predictions, transfer=args.transfer)
    print(json.dumps(receipt, indent=2))
