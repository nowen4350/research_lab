"""Compare historical projections with the same utility's later reported demand."""

import logging
import re
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from build_inputs import numbers, page
from ledger import read, report


def slide(root, key, n):
    return page(root, f"{key}.pdf", n, "utility-files.json")


def series(text, pattern, start, end):
    values = numbers(text, pattern.replace("VALUES", " ".join([r"([\d,]+)"] * (end - start + 1))))
    return {str(y): v for y, v in zip(range(start, end + 1), values, strict=True)}


def july(text, vintage):
    start, end = vintage - 4, vintage + 5
    if "Actual Forecast " + " ".join(f"Jul {y}" for y in range(start, end + 1)) not in text:
        raise ValueError("Missing or misaligned July history")
    return {
        k: series(text, re.escape(label) + r" VALUES Yr-Yr", start, end)
        for k, label in (
            ("centers", "Data Centers (#)"),
            ("contract_mva", "Contracted Capacity (MVA)"),
            ("coincident_mw", "Coincident Peak Load (MW)"),
        )
    }


def collect(root):
    editions = (
        (2023, "novec-23", 10),
        (2024, "novec-24", 14),
        (2025, "novec-25", 15),
        (2026, "novec-las26", 20),
    )
    novec = {str(y): july(slide(root, doc, n), y) for y, doc, n in editions}
    d23 = slide(root, "dom-2023", 9)
    d24 = slide(root, "dom-2024", 6)
    d25 = slide(root, "dom-2025", 5)
    latest = slide(root, "dom-las26", 3)
    projections = slide(root, "dom-las26", 10)
    if not all("Billing Demand (MW)" in x for x in (d23, d24, d25)) or "2026F" not in latest:
        raise ValueError("Check billing series and forecast year")
    # Slide 9 prints contract bars before the demand line. Do not mix them.
    dom = {
        "2023": series(d23, r"VALUES 0 2,000 4,000", 2017, 2040),
        "2024": series(d24, r"^6 VALUES - ", 2024, 2045),
        "2025": series(d25, r"^VALUES - ", 2013, 2030),
        "2026": series(latest, r"VALUES 0 1,000 2,000", 2013, 2026),
    }
    ramp = slide(root, "dom-las26", 5)
    comparison = slide(root, "exelon", 1)
    return {
        "novec_july": novec,
        "dom_billing_mw": {
            k: {t: x for t, x in row.items() if 2023 <= int(t) <= 2027} for k, row in dom.items()
        },
        "dom_2027_capacity_and_coincident_mw": [
            series(projections, k + r" VALUES", 2027, 2047)["2027"] for k in ("Capacity", "Demand")
        ],
        "dom_years_and_demand_pct": numbers(
            ramp, r"ramp period is (\d+) years maturing at a utilization rate of (\d+)%"
        ),
        "exelon_years_and_demand_pct": numbers(
            comparison, r"(\d+)-(\d+) year ramp assumption.+?Utilization Rate Assumption: (\d+)%"
        ),
    }


def compare(table, vintage, metric):
    year = str(vintage)
    prior = str(vintage - 1)
    target = str(vintage + 1)
    original = table[year][metric]
    following = table[target][metric]
    initial = original[year]
    return {
        "forecast": original[target],
        "previous_change_baseline": 2 * initial - original[prior],
        "actual_first": following[target],
        "actual_2026_edition": table["2026"][metric][target],
        "forecast_increase": original[target] - initial,
        "actual_increase": following[target] - following[year],
        "base_revision": following[year] - initial,
    }


def evaluate(records):
    table = records["novec_july"]
    reviews = {
        str(t + 1): {k: compare(table, t, k) for k in ("centers", "coincident_mw", "contract_mva")}
        for t in range(2023, 2026)
    }
    peak = [row["coincident_mw"] for row in reviews.values()]
    current = table["2026"]["coincident_mw"]
    billing = records["dom_billing_mw"]
    return {
        "reports": records,
        "novec_next_july": reviews,
        "novec_mean_absolute_error_mw": {
            method: round(mean(abs(r[method] - r["actual_first"]) for r in peak), 3)
            for method in ("forecast", "previous_change_baseline")
        },
        "novec_july_2027_mw": {
            "earliest": table["2023"]["coincident_mw"]["2027"],
            "previous": table["2025"]["coincident_mw"]["2027"],
            "latest": current["2027"],
            "previous_change_baseline": 2 * current["2026"] - current["2025"],
        },
        "dom_prior_year_billing_mw": {
            str(t): {
                "forecast": billing[str(t - 1)][str(t)],
                "actual_first": billing[str(t + 1)][str(t)],
                "actual_updated": billing["2026"][str(t)],
            }
            for t in (2024, 2025)
        },
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    # These PDFs contain thousands of bad unused object offsets. Check the visible rows.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    name = "utility-results.json"
    records = collect(args.root) if args.root else read(name)["reports"]
    report(evaluate(records), name, args.show)
