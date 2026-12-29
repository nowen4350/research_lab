"""Upper bounds on one buyer's share of US entries by deadline, in reported kg."""

from datetime import timedelta
from fractions import Fraction
from math import ceil

from steel_balance_census import (
    BLOCKS,
    CN,
    CONS,
    GEN,
    WORLD,
    exhaustive,
    read_report,
    reconcile,
    requests,
)
from steel_balance_census import PLATE_CODE as PLATE
from trade_forecast_data import check

DE, NL, GB = "Germany", "Netherlands", "United Kingdom"
FS = ("France", "Spain")
TIMES = BLOCKS["2023"]


def panel(folder):
    """Require annual controls and exact reconciliation to a separate country selection."""
    reports, countries = requests(folder)
    all_rows = []
    matched = 0
    for interval, section in (("monthly", "2023"), ("annual", "annual")):
        filename = "uto_i_" + section + ".json"
        q = reports[filename]
        dates = TIMES if interval == "monthly" else range(2023, 2027)
        req = dict(q, commodities=[PLATE], countries=list(countries), time=list(map(str, dates)))
        cells = read_report(folder, "uto_wide_" + interval + ".json", req, countries)
        control = read_report(folder, filename, q, countries)
        matched += exhaustive(cells, {k: v for k, v in control.items() if k[1] == PLATE})
        all_rows.append(cells)
    monthly, annual = all_rows
    reconcile(monthly, annual, TIMES, [])
    check(matched == 2 * (len(TIMES) + 4), "Incomplete origin controls")
    return monthly, dict(
        monthly_fields=len(monthly), annual_fields=len(annual), world_checks=matched
    )


def total(monthly, countries, months, measure=CONS):
    """Absent countries contribute zero only after testing all against world."""
    check(
        countries
        and len(countries) == len(set(countries))
        and (WORLD not in countries or len(countries) == 1),
        "Repeated country",
    )
    check(len(months) == len(set(months)) and set(months) <= set(TIMES), "Wrong month")
    return sum(monthly.get((t, PLATE, c, measure), 0) for t in months for c in countries)


def window(monthly, countries, start, end, measure=CONS):
    """Bracket by strictly interior and all intersecting months. Never interpolate."""
    check(start <= end, "Reversed deadline")
    a, b = (TIMES.index(d.year * 100 + d.month) for d in (start, end))
    return [
        total(monthly, countries, TIMES[a + 1 : b], measure),
        total(monthly, countries, TIMES[a : b + 1], measure),
    ]


def deadline(monthly, start, answer, days, manufacture, target):
    """Stress on a concentrated requirement. No inference that it was actually due."""
    check(0 < manufacture < days and target > 0 and start <= answer, "Invalid exercise")
    end = start + timedelta(days=days)
    groups = {
        "China": (CN,),
        "France_Spain": FS,
        "German_Dutch_UK": (DE, NL, GB),
        "UK": (GB,),
        "Canada": ("Canada",),
        "Taiwan": ("Taiwan",),
    }
    comparison = {}
    for label, origins in groups.items():
        lo, hi = window(monthly, origins, start, end)
        comparison[label] = {
            "all_us_entries_inner_outer": [lo, hi],
            "all_us_general_inner_outer": window(monthly, origins, start, end, GEN),
            "outer_if_start_after_manufacture": window(
                monthly, origins, start + timedelta(days=manufacture), end
            )[1],
            "full_request_uncovered_by_new_entries_alone": [max(0, target - hi), target],
        }

    def shifted(d):
        return window(monthly, FS, d, d + timedelta(days=days))

    ranges = [shifted(start + timedelta(days=j)) for j in range((answer - start).days + 1)]
    return {
        "assumed_start": start.isoformat(),
        "assumed_end": end.isoformat(),
        "origins": comparison,
        "France_Spain": {
            "start_dates_through_response": len(ranges),
            "max_outer_across_starts": max(r[1] for r in ranges),
            "min_inner_across_starts": min(r[0] for r in ranges),
            "if_start_at_response": shifted(answer),
            "if_grant_30_more_days": window(monthly, FS, start, end + timedelta(days=30)),
            "if_12_complete_months_from_filing_month": total(
                monthly, FS, TIMES[TIMES.index(start.year * 100 + start.month) :][:12]
            ),
        },
        "proportional_at_365_days_rounded_up": ceil(Fraction(days * target, 365)),
    }


def annual_test(monthly):
    """Compare annual request sizes with all US imports at several possible lags."""
    out = {}
    for label, group in (
        ("German_Dutch", (DE, NL)),
        ("Germany", (DE,)),
        ("Netherlands", (NL,)),
        ("World", (WORLD,)),
    ):

        def series(n=12, measure=CONS, countries=group):
            return [
                total(monthly, countries, TIMES[i : i + n], measure)
                for i in range(len(TIMES) - n + 1)
            ]

        a = series()
        j = TIMES.index(202306)
        out[label] = dict(
            from_June_2023=a[j],
            from_July_2023=a[j + 1],
            peak_12=max(a),
            peak_12_start=TIMES[a.index(max(a))],
            peak_12_general=max(series(12, GEN)),
            peak_12_windows=len(a),
            from_June_for_18=series(18)[j],
            from_June_for_24=series(24)[j],
        )
    return out
