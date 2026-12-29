"""Sensitivity to formal product-level petitions filed before August 23."""

import argparse
import logging
from collections import Counter, defaultdict
from pathlib import Path

from tariff_inputs import HERE, TRAIN, china, verify
from tariff_rank import check, predict
from tariff_score import RESULTS, resolve, swaps

from data.evidence import anchors, archived, read

RECORD = HERE / "target-calendar.json"


def split(rows, history):
    """Allow any subline in either early 2018 list to remove the entire HS6."""
    groups = defaultdict(list)
    for r in rows:
        counts = history[r["hs"]]
        if len(counts) != 6 or any(counts) != r["hit"] or any(counts[:2]) != r["first"]:
            raise ValueError("Historical eligibility mismatch")
        batch = "first" if r["first"] else ("later" if r["hit"] else "neither")
        groups[batch].append(r)
    return {k: {"products": len(g), **swaps(g, history)} for k, g in sorted(groups.items())}


def audit(result):
    baseline = read(RESULTS)["exploratory"]["annex_counts"]["exceptions"]
    if set(result) != {"first", "later", "neither"}:
        raise ValueError("Missing filing cohort")
    if any(r["disjoint"] != r["cover"] for r in result.values()):
        raise ValueError("Unverified filing cohort")
    for k in ("swaps", "violations", "disjoint", "cover"):
        if sum(r[k] for r in result.values()) != baseline[k]:
            raise ValueError("Detailed graph does not partition")
    return baseline["disjoint"] - result["first"]["disjoint"]


def rebuild(base, receipt, ranked):
    check(receipt, ranked)
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    for k, record in read(RECORD)["documents"].items():
        anchors(archived(base / "tariff-calendar/v1", k, record), record, compact=True)
    root = base / "tariff-test/v1"
    verify(root, outcomes=True)
    rows, _ = resolve(ranked, china(root / "sept19.pdf", 1717), china(root / "dec19.pdf", 3361))
    if tuple(TRAIN) != ("jul", "aug", "sep1", "sep2", "sep3", "sep4"):
        raise ValueError("Annex order changed")
    counts = [Counter(k[:6] for k in china(root / (name + ".pdf"), n)) for name, n in TRAIN.items()]
    return split(rows, {r["hs"]: tuple(c[r["hs"]] for c in counts) for r in rows})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    args = cli.parse_args()
    result = read(RECORD)["results"]
    if args.root is not None:
        if rebuild(args.root, *predict(args.root / "tariff-test/v1")) != result:
            raise ValueError("Filing cohorts changed")
        print("23 original inputs, two policy records and 12 anchors checked")
    print("Disjoint contradictions outside the first window:", audit(result))
