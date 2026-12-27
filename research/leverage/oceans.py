"""Keep forecast events distinct and recover CDF bounds from published quantiles."""

import argparse
import json
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent
PROBS = (5, 20, 50, 80, 95)


def bracket(quantiles, year):
    """Under the lower discrete quantile convention. Upper endpoint conservative."""
    if len(quantiles) != len(PROBS) or sorted(quantiles) != list(quantiles):
        raise ValueError("Need ordered quantiles")
    return [
        max([0] + [p for p, y in zip(PROBS, quantiles, strict=True) if y <= year]),
        min([100] + [p for p, y in zip(PROBS, quantiles, strict=True) if y > year]),
    ]


def calculate():
    years = {
        "area_extent": [2032, 2036, 2041, 2045, 2049],
        "area_thickness": [2029, 2032, 2035, 2038, 2040],
        "area_volume": [2022, 2023, 2025, 2027, 2029],
    }
    return {
        "probability_percent": list(PROBS),
        "manual_table3_ssp245_first_september_area_at_most_one": years,
        "outer_brackets_percent": {
            k: {str(t): bracket(v, t) for t in (2030, 2035, 2040, 2049)} for k, v in years.items()
        },
        "ar6_before_2050_september_area_strict_percent": [66, 100],
        "ar6_before_2100_abrupt_amoc_collapse_probability": None,
        "ar6_century_amoc_weakening_percent_probability": [90, 100],
        "portmann_ssp245_amoc_slowdown_pct_90_interval": [51 - 8, 51 + 8],
        "smolders_preprint_pre2050_tipping_pct_by_reanalysis": {
            "ORAS5": 59,
            "SODA": 91,
            "GLORYS": 92,
        },
        "onset_sensitivity_points": 92 - 59,
    }


def verify(root):
    records = read(HERE / "oceans-files.json")
    if set(records) != {
        "am",
        "freq",
        "summary",
        "review",
        "eu",
        "rate",
        "crit",
        "baker",
        "daily",
        "weak",
    }:
        raise ValueError("Incomplete source list")
    for k, rec in records.items():
        anchors(archived(root / "oceans/v1", k, rec), rec, compact=True)
    return sum(len(rec["checks"]) for rec in records.values())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json:
        print(json.dumps(calculate(), indent=2))
        return
    if calculate() != read(HERE / "oceans.json"):
        raise ValueError("Recheck thresholds and percentages")
    if args.root:
        print(verify(args.root), "passages in ten sources")
    print("12 first-event brackets, separate slowdown and onset, no AR6 collapse point estimate")


if __name__ == "__main__":
    main()
