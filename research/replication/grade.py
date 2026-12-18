"""Score frozen decisions on the disjoint evaluation families."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

from forecast import HERE, freeze, read
from packets import COST, POLICIES
from sites import ROOT


def actual_rates(rows, omit=None):
    hits = defaultdict(list)
    for task, _, family, hit in rows:
        if family != omit:
            hits[task].append(hit)
    return {key: F(sum(values), len(values)) for key, values in hits.items()}


def score(predictions, rates):
    """Expected counts per review, equally weighting the decisions in each task set."""
    if not rates or rates.keys() - predictions.keys():
        raise ValueError("Missing tasks for scoring")
    table = {}
    for method in POLICIES:
        row = defaultdict(F)
        for task, rate in rates.items():
            values = predictions[task][method]
            for key, value in values.items():
                row[key] += value
            row["false_high"] += values["forecast_high"] * (1 - rate)
            row["miss"] += (1 - values["forecast_high"]) * rate
        row["error_loss"] = 2 * row["false_high"] + row["miss"]
        row["total_loss"] = row["error_loss"] + COST * row["packets"]
        table[method] = dict(row)
    for row in table.values():
        gross = table["stop"]["error_loss"] - row["error_loss"]
        row["net_gain"] = table["stop"]["total_loss"] - row["total_loss"]
        row["predicted_net_gain"] = row["predicted_gross_gain"] - COST * row["packets"]
        row["break_even_cost"] = gross / row["packets"] if row["packets"] else None
    return table


def margin(table, control="uniform"):
    return table[control]["total_loss"] - table["value"]["total_loss"]


def summary(predictions, slates, rows):
    rates = actual_rates(rows)
    if rates.keys() != predictions.keys() or any(slates[k] != s for k, s, _, _ in rows):
        raise ValueError("Evaluation tasks differ from predictions")
    table = score(predictions, rates)
    by_slate = {}
    for group in sorted(set(slates.values())):
        subset = {key: r for key, r in rates.items() if slates[key] == group}
        by_slate[str(group)] = {"tasks": len(subset), "margin": margin(score(predictions, subset))}
    families = {family for _, _, family, _ in rows}
    sensitivity = []
    for family in families:
        kept = actual_rates(rows, omit=family)
        if kept.keys() != rates.keys():
            raise ValueError("Insufficient observations for source deletion")
        sensitivity.append(margin(score(predictions, kept)))
    beats_controls = all(margin(table, m) > 0 for m in ("stop", "uniform", "fixed", "uncertainty"))
    return {
        "tasks": len(rates),
        "evaluation_estimates": len(rows),
        "evaluation_families": len(families),
        "mean_crossing_probability": sum(rates.values()) / len(rates),
        "uniform_minus_value_loss": margin(table),
        "by_slate": by_slate,
        "omit_one_family_range": [min(sensitivity), max(sensitivity)],
        "advance": beats_controls and all(s["margin"] > 0 for s in by_slate.values()),
        "policies": table,
    }


def rounded(data):
    return json.loads(json.dumps(data, default=lambda f: round(float(f), 8)))


def evaluate(root, *, verify=False):
    predictions, slates, _ = freeze(root, verify=True)
    rows, fingerprint = read(root, "test")
    results = rounded({"evaluation_sha256": fingerprint, **summary(predictions, slates, rows)})
    if verify and results != json.loads((HERE / "results.json").read_bytes()):
        raise ValueError("Scores differ from the reference results")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true", help="Verify the published scores")
    args = parser.parse_args()
    results = evaluate(args.root, verify=args.check)
    if args.check:
        print(
            f"Verified {results['tasks']} tasks, {results['evaluation_estimates']} evaluation "
            f"estimates, {len(POLICIES)} policies and {results['evaluation_families']} deletions."
        )
    else:
        print(json.dumps(results, indent=2))
