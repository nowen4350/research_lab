"""Test the new Treasury codes against the original cohorts, decisions and scores."""

import argparse
import json
import os
from pathlib import Path

from funding_review import SEAL, canonical, forecast, missing
from grade_review import score
from grant_study import HERE, bind, catalog, digest, extract, measure, money_string, save, year_path


def compare(db, root, reference, *, pubmed=None):
    """Use the same ZIPs and publication years. Change only the reader digest."""
    year = reference["fy"]
    revised = dict(reference, projection=extract.recipe())
    inputs, data = bind(db, root, year, pubmed=pubmed, reference=revised)
    actual = dict(inputs, **measure(db, data))
    if json.loads(json.dumps(actual, default=money_string)) != revised:
        raise ValueError(f"Changed FY{year} result. Publish a new comparison.")
    added, matched = db.execute("""
        SELECT (SELECT count(*) FROM actions WHERE assistance_type IN ('F001','F002')),
               (SELECT count(*) FROM matched_actions WHERE assistance_type IN ('F001','F002'))
    """).fetchone()
    if matched:
        raise ValueError("A new action entered the study. Review even if aggregates agree.")
    if pubmed:
        target = year_path(root, inputs)
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(target, data)
    print(year, added, "additional actions,", matched, "in the matched projects")
    return review_sets(db, year)


def review_sets(db, year):
    unknown = db.execute("SELECT project FROM first_seen WHERE undated>0").fetchall()
    return missing(db, year, 2), set(missing(db, year, 5)), {r[0] for r in unknown}


def check(root, *, pubmed=None):
    original = json.loads((HERE / "fy2016-v1.json").read_bytes())
    test = json.loads((HERE / "fy2019-v1.json").read_bytes())
    if original["projection"] != test["projection"] or test["projection"] == extract.recipe():
        raise ValueError("Expected one archived reader and one different reader")
    with catalog.connect() as db:
        training, labels, _ = compare(db, root, original, pubmed=pubmed)
    with catalog.connect() as db:
        eligible, gaps, unknown = compare(db, root, test, pubmed=pubmed)
    check_review(training, labels, eligible, gaps, unknown)


def check_review(training, labels, eligible, gaps, unknown):
    seal = json.loads(SEAL.read_bytes())
    result = json.loads((HERE / "transfer-v1.json").read_bytes())
    choices = forecast(training, labels, eligible)
    if digest(canonical(choices)) != seal["choices_sha256"]:
        raise ValueError("New reader changed the frozen choices")
    scored = score(choices, gaps, unknown & eligible.keys())
    if {"commitment_sha256": digest(SEAL.read_bytes()), **scored} != result:
        raise ValueError("New reader changed the held-out score")
    print("Matched all aggregates,", len(eligible), "forecasts, two lists and review scores")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--pubmed", type=Path, help="Rebuild the two verified year lookups")
    args = parser.parse_args()
    check(args.root, pubmed=args.pubmed)
