"""Rebuild the cost of one success, paying for every recorded attempt."""

import argparse
import json
from collections import Counter
from datetime import date
from math import isclose, isfinite
from pathlib import Path

from data.evidence import archived, read

HERE = Path(__file__).parent
CUTOFFS = ("2025-07-31", "2025-08-31", "2025-09-30", "2025-12-31", "2026-02-28")
FLOORS = (50, 60, 70, 75)
COMPARISON = ("MiniMax M2.5 (high)", "Gemini 3 Flash (high)")


def cost(total, n, per_attempt, issues=500):
    if not (0 < n <= issues) or not all(isfinite(i) and i >= 0 for i in (total, per_attempt)):
        raise ValueError("Check cost and count")
    return (total + issues * per_attempt) / n


def extract(root):
    ledger = read(HERE / "outlook-files.json")
    doc = read(archived(root / "outlook/v1", "swe", ledger["swe"]))
    (runs,) = [g["results"] for g in doc["leaderboards"] if g["name"] == "Verified"]
    counts = Counter()
    eligible = []
    universe = None
    pair = {}
    for r in runs:
        if r["agent"] != "mini-SWE-agent" or not r.get("cost"):
            counts["no_price_or_other_agent"] += 1
            continue
        details = r.get("per_instance_details")
        if not details or len(details) != 500:
            counts["missing_details"] += 1
            continue
        if any(
            type(t["resolved"]) is not bool or t["cost"] is None or t["cost"] < 0
            for t in details.values()
        ):
            raise ValueError("Incomplete outcome or cost")
        passed = {name for name, x in details.items() if x["resolved"]}
        if not isclose(len(passed), r["resolved"] * 5) or not isclose(
            sum(t["cost"] for t in details.values()), r["cost"]
        ):
            counts["inconsistent"] += 1
            continue
        if universe is None:
            universe = set(details)
        if set(details) != universe:
            raise ValueError("Change of task set")
        if (
            r["name"] in COMPARISON
            and r["date"] == "2026-02-17"
            and r["mini-swe-agent_version"] == "2.0.0"
        ):
            if r["name"] in pair:
                raise ValueError("Duplicate comparison")
            pair[r["name"]] = passed
        eligible.append(
            dict(
                date=r["date"],
                system=r["name"],
                agent_version=r["mini-swe-agent_version"],
                passes=len(passed),
                dollars=r["cost"],
                failed_dollars=round(
                    sum(t["cost"] for t in details.values() if not t["resolved"]), 6
                ),
                zero_price_issues=sum(t["cost"] == 0 for t in details.values()),
            )
        )
    left, right = (pair[k] for k in COMPARISON)
    return dict(
        total=len(runs),
        excluded=dict(counts),
        eligible=sorted(eligible, key=lambda t: (t["date"], t["system"])),
        matched={
            "systems": list(COMPARISON),
            "both": len(left & right),
            "left_only": len(left - right),
            "right_only": len(right - left),
            "neither": len(universe - left - right),
        },
    )


def pick(rows, cutoff, floor, overhead=0):
    valid = [
        r
        for r in rows
        if date.fromisoformat(r["date"]) <= date.fromisoformat(cutoff) and r["passes"] >= 5 * floor
    ]
    if not valid:
        return None

    def price(r):
        return cost(r["dollars"], r["passes"], overhead)

    winner = min(valid, key=price)
    return {
        "system": winner["system"],
        "date": winner["date"],
        "passes": winner["passes"],
        "per_success": round(price(winner), 6),
    }


def labor(source):
    sample = source["logging_change"]["if_mean_covers_all_starters"]
    baseline = sample["without_ai_min"]
    assisted = sample["with_ai_min"]
    # The source rounded the lower and upper bounds in opposite directions.
    endpoints = (assisted[0] / baseline[1], assisted[1] / baseline[0])
    if not all(
        isclose(a, b, abs_tol=0.000102)
        for a, b in zip(endpoints, sample["with_over_without"], strict=True)
    ):
        raise ValueError("Recheck joint bounds")

    def bounds(fee):
        low = (assisted[0] + fee) / baseline[1]
        high = (assisted[1] + fee) / baseline[0]
        return {
            "cost_ratio": [round(v, 5) for v in (low, high)],
            "passes_per_dollar_ratio": [round(1 / v, 5) for v in (high, low)],
            "spend_with_20pct_growth": [round(1.2 * v, 5) for v in (low, high)],
        }

    before, after = source["counterexample"]["total_min"]
    return {
        "assumed_hourly_dollars": 60,
        "fees_per_pass": {str(k): bounds(k) for k in [0, 10, 20, 25]},
        "break_even_fee": sample["saved_min"],
        "metr_minutes_ratio": round(after / before, 5),
    }


def build(table):
    rows = table["eligible"]
    if len(rows) + sum(table["excluded"].values()) != table["total"] or not rows:
        raise ValueError("Wrong coverage")
    for r in rows:
        if not (
            0 < r["passes"] <= 500 and 0 <= r["failed_dollars"] <= r["dollars"] and r["dollars"] > 0
        ):
            raise ValueError("Wrong denominator or costs")
    match = table["matched"]
    if sum(match[k] for k in ["both", "left_only", "right_only", "neither"]) != 500:
        raise ValueError("Wrong overlap")
    a, b = (
        [r for r in rows if r["system"] == name and r["date"] == "2026-02-17"]
        for name in COMPARISON
    )
    if (
        len(a) != 1
        or len(b) != 1
        or [a[0]["passes"], b[0]["passes"]]
        != [match["both"] + match[k] for k in ["left_only", "right_only"]]
    ):
        raise ValueError("Wrong overlap margins")
    curve = {str(floor): {d: pick(rows, d, floor) for d in CUTOFFS} for floor in FLOORS}

    def advantages(fee):
        def winner(cutoff):
            return pick(rows, cutoff, 70, fee)["per_success"]

        return round(winner(CUTOFFS[2]) / winner(CUTOFFS[-1]), 4)

    return {
        "ledger": table,
        "cheapest_by_cutoff": curve,
        "passes_per_dollar_factor_70pct_floor": {
            str(fee): advantages(fee) for fee in (0, 1, 10, 60)
        },
        "labor": labor(read(HERE.parent / "production-graph/taskinputs.json")),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json and args.root:
        print(json.dumps(build(extract(args.root)), indent=2))
        return
    saved = read(HERE / "outlook.json")
    if build(saved["ledger"]) != saved or args.root and build(extract(args.root)) != saved:
        raise ValueError("Recheck the cost comparison")
    print(
        f"Verified {len(saved['ledger']['eligible'])} systems, 500 tasks, 20 prices, four fees",
        "with archived results" if args.root else "from aggregates",
    )


if __name__ == "__main__":
    main()
