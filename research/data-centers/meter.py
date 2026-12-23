"""Exploratory forecasts of NOVEC's July data center peak from its own reported history."""

from argparse import ArgumentParser
from statistics import mean

from ledger import read, report

METRIC = "coincident_mw"
TARGETS = (2024, 2025, 2026)
METHODS = {
    "no_change": lambda y: y[-1],
    "last_increase": lambda y: 2 * y[-1] - y[-2],
    "last_growth": lambda y: y[-1] ** 2 / y[-2],
    "three_year_increase": lambda y: y[-1] + (y[-1] - y[-4]) / 3,
    "three_year_growth": lambda y: y[-1] * (y[-1] / y[-4]) ** (1 / 3),
}


def history(reports, vintage, metric=METRIC):
    """Return the four July actuals ending in the report's own year, as printed in that report."""
    row = reports[str(vintage)][metric]
    return [row[str(y)] for y in range(vintage - 3, vintage + 1)]


def predict(reports, vintage):
    known = history(reports, vintage)
    return {name: method(known) for name, method in METHODS.items()}


def value(reports, edition, year, metric=METRIC):
    if year > edition:
        raise ValueError(f"July {year} is a projection in the {edition} report")
    return reports[str(edition)][metric][str(year)]


def projection(reports, target, metric=METRIC):
    return reports[str(target - 1)][metric][str(target)]


def backtest(reports, edition=None):
    """Score against the first actual, or one later edition as a revision check."""
    rows = {}
    for t in TARGETS:
        actual = value(reports, edition or t, t)
        forecasts = predict(reports, t - 1) | {"utility": projection(reports, t)}
        rows[t] = {
            "actual": actual,
            "error": {k: forecast - actual for k, forecast in forecasts.items()},
        }
    return rows


def mae(rows, skip=None):
    kept = [r["error"] for t, r in rows.items() if t != skip]
    return {k: mean(abs(e[k]) for e in kept) for k in kept[0]}


def split(n0, mw0, n1, mw1):
    """Split a MW difference into centers and MW per center, giving each half the overlap."""
    d0, d1 = mw0 / n0, mw1 / n1
    return {
        "total_mw": mw1 - mw0,
        "centers_mw": (n1 - n0) * (d0 + d1) / 2,
        "mw_per_center_mw": (d1 - d0) * (n0 + n1) / 2,
        "centers_mw_by_order": sorted([(n1 - n0) * d0, (n1 - n0) * d1]),
    }


def intensity(reports, target, edition=None):
    """Explain the utility's miss, then try the counts with MW per center held at its last value."""
    edition = edition or target
    n, mw = (value(reports, edition, target, k) for k in ("centers", METRIC))
    planned_n, planned_mw = (projection(reports, target, k) for k in ("centers", METRIC))
    base_n, base_mw = (value(reports, target - 1, target - 1, k) for k in ("centers", METRIC))
    density = base_mw / base_n
    return {
        "mw_per_center": {
            "last_known": density,
            "utility": planned_mw / planned_n,
            "actual": mw / n,
        },
        "actual_minus_utility": split(planned_n, planned_mw, n, mw),
        "error_at_last_density": {
            "actual_centers_hindsight": n * density - mw,
            "utility_centers": planned_n * density - mw,
        },
    }


def tidy(x):
    if isinstance(x, dict):
        return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, list):
        return [tidy(v) for v in x]
    return round(x, 2) if isinstance(x, float) else x


def evaluate(reports):
    first = backtest(reports)
    centers = {t: intensity(reports, t) for t in TARGETS}
    base = {k: value(reports, 2026, 2026, k) for k in ("centers", METRIC)}
    forecast = predict(reports, 2026)
    return tidy(
        {
            "status": "exploratory, chosen after all three outcomes were known",
            "backtest": first,
            "mean_absolute_error_mw": mae(first),
            "mean_signed_error_mw": {
                k: mean(r["error"][k] for r in first.values()) for k in (*METHODS, "utility")
            },
            "mean_absolute_error_mw_without": {t: mae(first, t) for t in TARGETS},
            "mean_absolute_error_mw_on_2026_edition": mae(backtest(reports, 2026)),
            "july_2027_mw": forecast,
            "july_2027_less_past_errors_mw": {
                k: sorted(v - r["error"][k] for r in first.values()) for k, v in forecast.items()
            },
            "july_2027_utility_mw": projection(reports, 2027),
            "centers": {
                "by_target": centers,
                "mean_absolute_error_mw": {
                    k: mean(abs(r["error_at_last_density"][k]) for r in centers.values())
                    for k in ("actual_centers_hindsight", "utility_centers")
                },
                "on_2026_edition": {
                    t: intensity(reports, t, 2026)["actual_minus_utility"] for t in TARGETS
                },
                "july_2027_utility_centers_at_2026_density_mw": projection(reports, 2027, "centers")
                * base[METRIC]
                / base["centers"],
            },
        }
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    records = read("utility-results.json")["reports"]["novec_july"]
    report(evaluate(records), "meter-results.json", args.show)
