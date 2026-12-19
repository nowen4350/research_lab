"""Run the original grant SQL and frozen decisions on the reduced ledgers alone."""

import argparse
import json
from pathlib import Path

from compare_readers import check_review, review_sets
from funding_amounts import summarize
from grant_study import HERE, cohort, measure, money_string

from data.marts import open_mart, read_lock


def check_year(root, difference):
    year = difference["fy"]
    name = f"r01-{year}-v1"
    spec = read_lock(name)
    inputs = {k: v["inputs"] for k, v in spec["nodes"].items()}
    awards, papers = inputs["awards"], inputs["papers"]
    source = {
        "fy": year,
        "releases": {**awards["releases"], **papers["releases"]},
        "pubmed": papers["pubmed"],
        "years_sha256": papers["years_sha256"],
        "projection": awards["projection"],
    }
    if spec["variables"] != {"fy": year, "through_year": 2025} or any(
        v["projection"] != difference["projection"] or v["fy"] != year for v in inputs.values()
    ):
        raise ValueError("Unexpected reader, fiscal year or publication window")
    reference = json.loads((HERE / f"fy{year}-v1.json").read_bytes())
    # As in compare_readers, the follow-up used the expanded Treasury reader.
    reference["projection"] = difference["projection"]
    with open_mart(name, root, deep=True) as db:
        cohort(db, year)
        actual = {**source, **measure(db)}
        if json.loads(json.dumps(actual, default=money_string)) != reference:
            raise ValueError(f"Changed FY{year} results or inputs")
        comparison = {
            **source,
            "adjacent_sha256": inputs["neighbors"]["adjacent_sha256"],
            **summarize(db, reference),
        }
        if json.loads(json.dumps(comparison, default=money_string)) != difference:
            raise ValueError(f"Changed FY{year} amounts or neighboring releases")
        print(
            name,
            actual["coverage"]["nih"],
            "NIH projects,",
            comparison["totals"]["gaps"],
            "annual differences",
        )
        return review_sets(db, year)


def check(root):
    original, test = json.loads((HERE / "differences-v1.json").read_bytes())
    if (original["fy"], test["fy"]) != (2016, 2019):
        raise ValueError("Expected FY2016 training and FY2019 evaluation")
    training, labels, _ = check_year(root, original)
    eligible, gaps, unknown = check_year(root, test)
    check_review(training, labels, eligible, gaps, unknown)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    check(parser.parse_args().root)
