"""Choose records using only two-year eligibility, R01 institute and award-year dollars."""

import argparse
import json
import os
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from grant_study import HERE, attach_years, bind, catalog, digest, save, year_path

BUDGET = 100
WEIGHT = 20
TRAIN = 2016
TEST = 2019
PROTOCOL = HERE / "protocol.md"
SEAL = HERE / "commitment-v1.json"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def group(key, cents):
    if not re.fullmatch("R01[A-Z]{2}[0-9]{6}", key):
        raise ValueError("Unexpected core R01 number")
    return key[3:5], int(cents >= 25_000_000) + int(cents >= 50_000_000)


def missing(db, year, horizon):
    """Return only projects without a link in the specified window and their net cents."""
    rows = db.execute(
        """
        SELECT project, net FROM cohort ANTI JOIN (
            SELECT project FROM pairs JOIN paper_years USING (pmid)
            WHERE pub_year BETWEEN ? AND ?
        ) USING (project) ORDER BY project
    """,
        [year + 1, year + horizon],
    ).fetchall()
    return {key: int(net * 100) for key, net in rows}


def forecast(training, gaps, eligible):
    if not set(gaps) <= training.keys() or not training or len(eligible) < BUDGET:
        raise ValueError("Missing training records or insufficient review candidates")
    pooled = Fraction(len(gaps), len(training))
    counts = Counter(group(k, v) for k, v in training.items())
    hits = Counter(group(k, training[k]) for k in gaps)
    rows = []
    for project, cents in sorted(eligible.items()):
        cell = group(project, cents)
        probability = (hits[cell] + WEIGHT * pooled) / (counts[cell] + WEIGHT)
        rows.append([project, cents, probability.numerator, probability.denominator])

    def choose(score):
        ordered = sorted(rows, key=lambda r: (-score(r), digest(r[0].encode("ascii"))))
        return [r[0] for r in ordered[:BUDGET]]

    return {
        "pooled": [pooled.numerator, pooled.denominator],
        "forecasts": rows,
        "grouped": choose(lambda r: Fraction(r[2], r[3])),
        "largest": choose(lambda r: r[1]),
    }


def plan(root, *, pubmed=None, expected=None):
    baseline = (HERE / "fy2016-v1.json").read_bytes()
    reference = json.loads(baseline)
    with catalog.connect() as db:
        _, data = bind(db, root, TRAIN, reference=reference)
        attach_years(db, data)
        training, gaps = missing(db, TRAIN, 2), missing(db, TRAIN, 5)
    if (len(training), len(gaps)) != (711, 155):
        raise ValueError("Training screen differs from the protocol")
    with catalog.connect() as db:
        inputs, data = bind(
            db, root, TEST, pubmed=pubmed, reference=expected["inputs"] if expected else None
        )
        if inputs["pubmed"] != reference["pubmed"]:
            raise ValueError("Expected the same PubMed snapshot")
        attach_years(db, data)
        eligible = missing(db, TEST, 2)
    decisions = forecast(training, gaps, eligible)
    seal = {
        "protocol_sha256": digest(PROTOCOL.read_bytes()),
        "training_sha256": digest(baseline),
        "inputs": inputs,
        "budget": BUDGET,
        "candidates": len(eligible),
        "choices_sha256": digest(canonical(decisions)),
    }
    if expected is not None and seal != expected:
        raise ValueError("Frozen inputs, forecast or selections changed. Stop before scoring.")
    if pubmed:
        target = year_path(root, inputs)
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(target, data)
    return decisions, seal


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--pubmed", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", type=Path)
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.record and not args.pubmed:
        parser.error("--record needs --pubmed")
    expected = json.loads(SEAL.read_bytes()) if args.check else None
    choices, seal = plan(args.root, pubmed=args.pubmed, expected=expected)
    if args.record:
        path = args.root / "review" / f"review-choices-{seal['choices_sha256']}.json"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(path, canonical(choices))
        save(args.record, (json.dumps(seal, indent=2) + "\n").encode())
    print(seal["candidates"], "forecasts, two lists of", BUDGET, "checks", seal["choices_sha256"])


if __name__ == "__main__":
    main()
