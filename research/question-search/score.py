"""Verify the ranking commitment before opening NIST judgments. Export only aggregates."""

import argparse
import json
import os
from pathlib import Path

from commitment import HERE, frozen
from comparison import minimum_reviews
from materials import checked
from measure import evaluate, pending, transfer

GRADES = {
    "qrels-treceval-2014.txt": "db0c9919b33d4dc28dc03a3735b4b1960773617efdb64d33359a2a6347a232ce",
    "qrels-treceval-2015.txt": "e632fd009deb30a67f34a7bab86fcee7e5911fe29058c8ff80dc3bfc98f26a27",
}


TRANSFER_GRADES = {
    "qrels-treceval-2016.txt": "285fcf088b81ea3ad926b054d92aaddf24b148287f9f574c8edccbf21b5ed3ac"
}


def labels(folder, years=(2014, 2015)):
    result = {(y, i): {} for y in years for i in range(1, 31)}
    for year in years:
        path = folder / f"qrels-treceval-{year}.txt"
        for text in path.read_text().splitlines():
            if not text.strip():
                continue
            topic, iteration, pmc, level = text.split()
            key = (year, int(topic))
            paper, grade = int(pmc), int(level)
            if iteration != "0" or key not in result or paper < 1 or grade not in (-1, 0, 1, 2):
                raise ValueError(f"Unexpected judgment in {path.name}")
            if paper in result[key]:
                raise ValueError(f"Duplicate judgment in {path.name}")
            result[key][paper] = grade
    if any(not any(v >= 0 for v in case.values()) for case in result.values()):
        raise ValueError("A topic lacks judgments")
    return result


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("predictions", type=Path)
    p.add_argument("grades", type=Path)
    p.add_argument("--fetch", action="store_true", help="download missing assessment files")
    p.add_argument("--queue", type=Path, help="new private JSON for follow-up review")
    p.add_argument("--check", action="store_true", help="verify the published aggregates")
    p.add_argument("--transfer", action="store_true", help="score the ICU summaries separately")
    p.add_argument(
        "--budget",
        action="store_true",
        help="show the fewest reviews that could establish each conclusion",
    )
    args = p.parse_args()
    if args.budget and not args.check:
        p.error("--budget requires --check")
    rows, available = frozen(args.inputs, args.predictions, transfer=args.transfer)
    if args.transfer:
        checked(args.grades, TRANSFER_GRADES, fetch=args.fetch)
        grades = labels(args.grades, (2016,))
        eligible = set(map(int, (args.inputs / "docnos-2014.txt").read_text().splitlines()))
        result = transfer(rows, grades, available, eligible)
        reference = HERE / "transfer-results.json"
    else:
        checked(args.grades, GRADES, fetch=args.fetch)
        grades = labels(args.grades)
        result = evaluate(rows, grades, available)
        reference = HERE / "results.json"
    if args.check and result != json.loads(reference.read_text()):
        raise ValueError("Aggregate comparison differs from the published run")
    if args.queue:
        _, queue = pending(rows, grades)
        with args.queue.open("x") as f:
            json.dump(queue, f, indent=2)
            f.write("\n")
    if args.check:
        print(f"Verified all {len(rows)} cases against the committed predictions and results.")
        if args.budget:
            pairs = [
                (
                    r["orders"]["summary"][:5],
                    r["orders"]["question"][:5],
                    grades[r["year"], r["topic"]],
                )
                for r in rows
            ]
            print(json.dumps(minimum_reviews(pairs)))
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
