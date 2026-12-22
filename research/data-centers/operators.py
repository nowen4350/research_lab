"""Company-reported consumption and the growth of previously reporting campuses."""

import argparse
import re
from pathlib import Path

from build_inputs import numbers, page
from ledger import report

YEARS = range(2021, 2026)


def series(text, label):
    # A space after the thousands separator in the first Google observation.
    hits = numbers(text.replace(", ", ","), label + r" ([\d,]+)" * 5)
    return dict(zip(YEARS, hits, strict=True))


def contributions(centers, leased, other, sites):
    """An en dash is an unreported value. Treat it as zero only to reconcile the table."""
    residual = {}
    for i, y in enumerate(YEARS):
        residual[y] = centers[y] - leased[y] - other[y] - sum(row[i] or 0 for row in sites)
    if not sites or max(map(abs, residual.values())) > 3:
        raise ValueError("Component totals do not reconcile")
    delta = centers[2025] - centers[2024]
    prior = [a for a in sites if a[-2] is not None]
    both = [a for a in prior if a[-1] is not None]
    added = [a for a in sites if a[-2] is None and a[-1] is not None]
    if len(prior) != len(both) or delta <= 0:
        raise ValueError("Unmodeled exit or no growth")
    pieces = {
        "continuing_rows": sum(row[-1] - row[-2] for row in both),
        "newly_reporting_rows": sum(row[-1] for row in added),
        "leased": leased[2025] - leased[2024],
        "other_related": other[2025] - other[2024],
        "rounding": residual[2025] - residual[2024],
    }
    if sum(pieces.values()) != delta:
        raise ValueError("Growth did not reconcile")
    return {
        "rows_in_both": len(both),
        "new_rows": len(added),
        "continuing_rows_increased": sum(r[-1] > r[-2] for r in both),
        "change_mwh": pieces,
        "share_pct": {k: round(100 * v / delta, 3) for k, v in pieces.items()},
        "annual_rounding_mwh": {str(y): v for y, v in residual.items()},
    }


def parse_sites(text):
    block = text.split("Data centers total", 1)[1].split("Leased data center facilities", 1)[0]
    rows = re.findall(r"\([^()]+\)" + r" ([\d,]+|–)" * 5, block)
    if len(rows) != 20:
        raise ValueError("Missing campus row")
    return [[None if x == "–" else int(x.replace(",", "")) for x in row] for row in rows]


def peak_bounds(approved_mw, peaks_mw, hours):
    """Bound common-hour demand given only a sum of individual maxima."""
    if approved_mw <= 0 or peaks_mw < 0 or hours <= 0:
        raise ValueError("Need positive approvals and hours and nonnegative peaks")
    return {
        "approved_mw": approved_mw,
        "sum_of_peaks_mw": peaks_mw,
        "peak_sum_over_approval_pct": round(100 * peaks_mw / approved_mw, 2),
        "hours": hours,
        "energy_ceiling_mwh": hours * peaks_mw,
    }


def texas(get):
    """Four different denominators. No conversion from approved load to chip usage."""
    past = get("tx-load.pdf", 9)
    cloud = get("tx-used.pdf", 16)
    peak = get("tx-peak.pdf", 9)
    survey = get("tx-survey.pdf", 4)
    water = get("tx-survey.pdf", 7)
    energy = get("tx-survey.pdf", 35)
    onsite = get("tx-survey.pdf", 36)
    firm = get("tx-survey.pdf", 41)
    if not all(
        [
            "average peak consumption per site was 49.8% of the requested MW" in past,
            "2022 through 2024" in past,
            "January of 2026, Data Centers’ actual MW growth was 15.5%" in cloud,
            "but not crypto mining" in cloud,
            "sum of the maximum value for each individual load per month" in peak,
            "including virtual currency mining facilities" in survey,
            "177.4 GW of requested grid demand" in survey,
            "86% of reported nameplate capacity is in planning" in onsite,
            "withdraw about 4.4 billion gallons" in water,
        ]
    ):
        raise ValueError("Check ERCOT definitions and reported quantities")
    approval, peaks = numbers(
        peak, r"Of the ([\d,]+) MW.*?monthly peak consumption of ([\d,]+) MW in November 2026"
    )
    total, responses = numbers(survey, r"(\d+) of the (\d+) total responses received are analyzed")
    planned, all_sites = numbers(energy, r"\((\d+) of (\d+)\) report they are constructing")
    (twh,) = numbers(energy, r"report about ([\d,]+) TWh of expected grid consumption in 2032")
    primary, enough, no_draw = numbers(
        onsite,
        r"only (\d+) plan to run any on-site primary generation "
        r"in normal operations, (\d+) have enough of it to supply that peak, "
        r"and only (\d+) expect no net draw",
    )
    threshold, has_firm = numbers(
        firm,
        r"Of the (\d+) sites whose on-site primary generation.*? (\d+) include firm generation",
    )
    missing, reported = numbers(
        water, r"facilities \((\d+)\) did not report on their water use.*?Of the (\d+) respondents"
    )
    if not (
        responses >= total == all_sites == missing + reported
        and planned >= primary >= enough == threshold >= has_firm
    ):
        raise ValueError("Inconsistent survey counts")
    return {
        "dc_2022_24_mean_site_peak_over_request_pct": 49.8,
        "cloud_mw_growth_jan_2025_to_jan_2026_pct": 15.5,
        # A local ERCOT November includes the fall-back hour on November 1.
        "approved_loads_nov_2026": peak_bounds(approval, peaks, 30 * 24 + 1),
        "proposals": {
            "responses": responses,
            "analyzed": total,
            "requested_gw": 177.4,
            "grid_twh_2032": twh,
            "implied_mean_gw_leap_year": round(twh / 8.784, 2),
            "on_site_including_backup": planned,
            "primary": primary,
            "primary_rated_to_cover_peak": enough,
            "of_these_including_firm": has_firm,
            "expect_no_net_draw": no_draw,
            "water_reporting": reported,
            "reported_annual_withdrawal_billion_gal": 4.4,
        },
    }


def run(root):
    def get(file, n=None):
        return page(root, file, n, "operator-files.json")

    google, meta = get("goog.pdf", 93), get("meta.pdf", 74)
    for text in [google, meta]:
        if "2021 2022 2023 2024 2025" not in text:
            raise ValueError("Wrong company years")
    g = series(google, "Data centers MWh")
    m = series(meta, "Data centers total")
    leased = series(meta, "Leased data center facilities")
    other = series(meta, "Other data center-related facilities")
    parts = contributions(m, leased, other, parse_sites(meta))
    withdrawal, discharge, consumed = numbers(
        get("goog.pdf", 96), r"Data centers Million gallons ([\d,]+) ([\d,]+) ([\d,]+)"
    )
    if withdrawal - discharge != consumed:
        raise ValueError("Water account does not reconcile")
    checks = [
        "active power capacity to more than 1.7 gigawatts by year-end" in get("coreplan.pdf", 8),
        "quarter ending March 31, 2026. The first phase consists of 504" in get("hive_plan.html"),
        "completed delivery of CB-3 in early July" in get("teraq2.html"),
    ]
    if not all(checks):
        raise ValueError("Earlier milestone not found")
    totals = {y: g[y] + m[y] for y in YEARS}
    return {
        "ercot": texas(get),
        "reported_dc_mwh": {
            k: {str(y): v for y, v in series.items()}
            for k, series in [("google", g), ("meta", m), ("sum", totals)]
        },
        "increase_2025_pct": {
            k: round(100 * (series[2025] / series[2024] - 1), 3)
            for k, series in [("google", g), ("meta", m), ("sum", totals)]
        },
        "meta_increment": parts,
        "water_2025_million_gallons": {
            "google": {"withdrawn": withdrawal, "consumed": consumed},
            "meta": {
                "withdrawn": series(get("meta.pdf", 75), "Data centers total")[2025],
                "consumed": series(get("meta.pdf", 76), "Data centers total")[2025],
            },
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(run(args.root), "operator-results.json", args.show)
