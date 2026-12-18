"""Prepare unlabelled policy review forms and compare the completed forms privately."""

import argparse
import json
import os
from collections import Counter
from pathlib import Path

from policy_search import EXAMPLES, REFERENCE, digest, summarize

# Version the wording as well as the response options. Never combine two editions.
GUIDE = Path(__file__).with_name("policy-form.md")
GROUPS = {"cca", "mixed", "other", "unclear"}
COMPARISONS = {
    "strategy",
    "positive",
    "regimen",
    "prognosis",
    "secondary",
    "other",
    "unclear",
    "missing",
}
DETAILS = {
    "eligibility",
    "timing",
    "action",
    "outcomes",
    "follow_up",
    "false_alarms",
    "harms",
    "negatives",
    "no_result",
}


def blank(refs, fingerprint, slot):
    """Use two reproducible orders and omit all search, example and assessment labels."""
    if slot not in ("a", "b") or not refs:
        raise ValueError("Need a review batch and slot a or b")
    keys = sorted(refs, key=lambda ref: digest([fingerprint, slot, ref]))
    return {
        "batch": fingerprint,
        "slot": slot,
        "reader_code": "",
        "independent": False,
        "rows": [
            {"ref": ref, "group": "", "comparison": "", "locator": "", "details": {}}
            for ref in keys
        ],
    }


def write_forms(directory, refs, fingerprint):
    directory.mkdir(parents=True, exist_ok=False)
    for slot in ("a", "b"):
        folder = directory / slot
        folder.mkdir()
        with (folder / "review.json").open("x") as f:
            json.dump(blank(refs, fingerprint, slot), f, indent=2)
            f.write("\n")


def decisions(form, records, fingerprint):
    keys = {"batch", "slot", "reader_code", "independent", "rows"}
    if (
        not isinstance(form, dict)
        or set(form) != keys
        or form["batch"] != fingerprint
        or form["slot"] not in ("a", "b")
        or not isinstance(form["reader_code"], str)
        or not form["reader_code"].strip()
        or type(form["independent"]) is not bool
        or not isinstance(form["rows"], list)
    ):
        raise ValueError("Incomplete form or wrong batch")
    by_id = {}
    for row in form["rows"]:
        if not isinstance(row, dict) or set(row) != {
            "ref",
            "group",
            "comparison",
            "locator",
            "details",
        }:
            raise ValueError("Expected the original fields")
        ref, group, kind = row["ref"], row["group"], row["comparison"]
        if ref not in records or ref in by_id:
            raise ValueError("Missing, unexpected or repeated report")
        if (
            group not in GROUPS
            or kind not in COMPARISONS
            or not isinstance(row["locator"], str)
            or not row["locator"].strip()
        ):
            raise ValueError(f"Check the classification and locator for {ref}")
        if (kind == "missing") == records[ref]["has_abstract"]:
            raise ValueError("Use missing only for unavailable abstracts")
        details = row["details"]
        expected = DETAILS if kind in {"strategy", "positive"} else set()
        if (
            not isinstance(details, dict)
            or set(details) != expected
            or any(not isinstance(v, str) or not v.strip() for v in details.values())
        ):
            raise ValueError(f"Use the full checklist for a possible policy comparison in {ref}")
        by_id[ref] = row
    if not records or by_id.keys() != records.keys():
        raise ValueError("Review every report once, leaving uncertainties explicit")
    return by_id


def counts(rows):
    studies = {r for r in rows if r not in EXAMPLES}
    return {
        "reports": len(studies),
        "comparisons": dict(sorted(Counter(rows[r]["comparison"] for r in studies).items())),
        "other_cancer_examples": len(rows.keys() & EXAMPLES),
    }


def compare(a, b, records, fingerprint):
    first, second = [decisions(form, records, fingerprint) for form in (a, b)]
    if (
        a["slot"] == b["slot"]
        or not (a["independent"] and b["independent"])
        or a["reader_code"].strip().casefold() == b["reader_code"].strip().casefold()
    ):
        raise ValueError("Two distinct readers must confirm independent review in separate slots")
    results = {}
    for key, refs in (
        ("reports", records.keys() - EXAMPLES),
        ("examples", records.keys() & EXAMPLES),
    ):
        contrary = uncertain = candidates = 0
        for ref in refs:
            x, y = first[ref], second[ref]
            if any(
                row["comparison"] in ("unclear", "missing") or row["group"] == "unclear"
                for row in (x, y)
            ):
                uncertain += 1
            elif (x["group"], x["comparison"]) != (y["group"], y["comparison"]):
                contrary += 1
            if any(row["comparison"] in ("strategy", "positive") for row in (x, y)):
                candidates += 1
        results[key] = {
            "total": len(refs),
            "unresolved": uncertain,
            "disagreements": contrary,
            "same_group_and_comparison": len(refs) - contrary - uncertain,
            "check_details_manually": candidates,
        }
    return results


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Local policy-input.json")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", type=Path, help="New private directory for two blank forms")
    action.add_argument("--count", type=Path, help="Validate and summarize one private form")
    action.add_argument("--compare", nargs=2, type=Path, help="Compare two independent forms")
    args = parser.parse_args()
    data = json.loads(args.cache.read_bytes())
    summary = summarize(data)
    if summary != json.loads(REFERENCE.read_bytes()):
        parser.error("Review forms need the reference snapshot")
    records = data["records"]
    fingerprint = digest([summary["input_sha256"], GUIDE.read_text()])
    if args.prepare:
        write_forms(args.prepare, records, fingerprint)
        print(f"Prepared two unlabelled forms with {len(records)} records each.")
        return
    if args.count:
        result = counts(decisions(json.loads(args.count.read_bytes()), records, fingerprint))
    else:
        a, b = [json.loads(path.read_bytes()) for path in args.compare]
        result = compare(a, b, records, fingerprint)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
