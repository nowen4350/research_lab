"""Replay selective second checks on the already scored, generated cohort statements."""

import argparse
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

import cohort_challenge as study
import cohort_claims as first
import cohort_scores as scores
import wording

FILE = Path(__file__).with_name("escalation.json")
ID = re.compile(rf"\b{first.ID}\b", re.ASCII | re.I)
RULES = ("none", "abstentions", "unparsed", "identified", "plus_bounds", "all")


def routes(text, result):
    """No access to scores, template names, source pairs or the later check."""
    unparsed = result["kind"] == "unparsed"
    identified = unparsed and len({k.upper() for k in ID.findall(text)}) == 2
    return {
        "none": False,
        "abstentions": result["verdict"] == scores.OPEN,
        "unparsed": unparsed,
        "identified": identified,
        "plus_bounds": identified or result["kind"] == "conditional",
        "all": True,
    }


def count(decisions):
    rows = {}
    for name in RULES:
        totals = Counter()
        for vote, flags, next_vote, truth in decisions:
            use = flags[name]
            answer = next_vote if use else vote
            totals["second_passes"] += int(use)
            totals["correct"] += int(answer == truth != scores.OPEN)
            totals["false_acceptances"] += int(answer == scores.SUPPORT and answer != truth)
            totals["false_contradictions"] += int(answer == scores.REFUTE and answer != truth)
            totals["missed"] += int(answer == scores.OPEN and truth != scores.OPEN)
            totals["left_unresolved"] += int(answer == truth == scores.OPEN)
            totals["overruled_correct"] += int(answer != vote == truth)
        if sum(
            v for k, v in totals.items() if k not in ("second_passes", "overruled_correct")
        ) != len(decisions):
            raise ValueError("Incomplete review")
        rows[name] = dict(totals)
    return rows


def replay(pairs, rows):
    tables = first.catalog([t for pair in pairs for t in pair])
    marked = scores.grade(pairs, rows)
    result = {"pairs": len(pairs), "statements": len(marked), "rules": {}}
    for method in ("categories", "total_only"):
        decisions = []
        for item, truth in marked:
            text = item["text"]
            old = first.check_cohort(text, tables, totals_only=(method == "total_only"))
            if old["verdict"] != item["decisions"][method]:
                raise ValueError("First pass changed")
            flags = routes(text, old)
            revised = wording.check_cohort(text, tables)["verdict"]
            decisions.append((old["verdict"], flags, revised, truth))
        result["rules"][method] = count(decisions)

    category = result["rules"]["categories"]
    budget = category["identified"]["second_passes"]
    pool = category["abstentions"]["second_passes"]
    if not 0 < budget <= pool:
        raise ValueError("No eligible statements")
    extra = category["abstentions"]["correct"] - category["none"]["correct"]
    result["random_abstentions_same_budget"] = {
        "checks": budget,
        "pool": pool,
        "expected_additional_correct": str(Fraction(extra * budget, pool)),
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out = replay(*study.frozen(args.folder))
    if args.check:
        if out != json.loads(FILE.read_bytes()):
            raise ValueError("Routing scores changed")
        print(
            f"Verified {len(RULES)} second-pass rules on {out['statements']} generated statements."
        )
    else:
        print(json.dumps(out, indent=2))
