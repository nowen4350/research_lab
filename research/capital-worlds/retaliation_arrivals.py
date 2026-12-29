"""Compare immutable Brazilian dispatch calendars with China reports."""

import json
from decimal import Decimal

from retaliation_beef import read as partner_reports
from retaliation_beef_plan import API
from retaliation_data import CN, HERE
from retaliation_dispatch import BR, LAGS, PERIODS, YEARS, queries, validate
from retaliation_observations import document, parse
from retaliation_score import rate

DIR = "retaliation-transfer/v1/arrivals"
LEDGER = HERE / "retaliation-arrival-inputs.json"


def manifest(root, codes):
    return {
        "retrieved": "2026-12-29",
        "endpoint": API,
        "documents": {n: document(root / DIR / n, url) for n, url, t in queries(codes)},
    }


def actual(root, codes):
    if json.loads(LEDGER.read_bytes()) != manifest(root, codes):
        raise ValueError("Arrival inputs changed")
    obs = {}
    for n, _, t in queries(codes):
        rows = parse(root / DIR / n, CN, t, codes, partners=(0, BR))
        for r in rows:
            if r["partnerCode"] != BR:
                continue
            if not (r["isReported"] and not r["isNetWgtEstimated"] and r["netWgt"] > 0):
                raise ValueError("Unusable arrival weight")
            obs[r["cmdCode"], t] = r["netWgt"]
    return obs


def month_test(implied, seen, codes, budget=0):
    """Pair every month on exactly the same products. Implied series are twice kg."""
    if list(implied) != list(LAGS) or not codes or budget < 0:
        raise ValueError("Bad comparison")
    errors = {}
    for t in PERIODS[:24]:
        for k in codes:
            if (k, t) not in seen:
                raise ValueError("Incomplete dispatch comparison")
    for year in (2023, 2024):
        periods = [(i, t) for i, t in enumerate(PERIODS) if t // 100 == year]
        totals = [sum(2 * seen[k, t] for k in codes) for i, t in periods]
        if min(totals) <= 0:
            raise ValueError("No positive monthly denominator")
        series = {}
        for name, grid in implied.items():
            raw = [[grid[k][i] - 2 * seen[k, t] for k in codes] for i, t in periods]
            by_month = [sum(map(abs, x)) for x in raw]
            series[name] = dict(
                loss=sum(by_month),
                errors=by_month,
                absolute=rate(float(sum(by_month)), float(sum(totals))),
                signed=rate(float(sum(map(sum, raw))), float(sum(totals))),
            )
        if year == 2023:
            selected = min(series, key=lambda k: series[k]["loss"])
            first, second = sorted(v["loss"] for v in series.values())[:2]
            # Quantities are twice kg. Each loss can move by twice the kg correction.
            threshold = float(second - first) / 4
            errors["margin_kg"] = threshold * 2
            errors["correction_threshold_kg"] = threshold
            errors["best_by_observed_months"] = selected
            errors["picked"] = selected if budget == 0 or threshold > budget else None
        a, b = series["same"], series[selected]
        gain = a["loss"] - b["loss"]
        changes = [
            rate(float(gain - u + v), float(sum(totals) - d))
            for u, v, d in zip(a["errors"], b["errors"], totals, strict=True)
        ]
        errors[str(year)] = {
            "months": len(totals),
            "methods": {
                k: {"absolute": v["absolute"], "signed": v["signed"]} for k, v in series.items()
            },
            "improvement": rate(float(gain), float(sum(totals))),
            "omit_month": [min(changes), max(changes)],
            "improved": gain > 0,
        }
    return errors


def annual(grid, data, codes, common, partners):
    """Adjust only a common recorded route. Keep every other supplier and gap fixed."""
    checks = {}

    def kg(schedule, keys, year):
        return sum(
            Decimal(schedule[k][i]) / 2
            for k in keys
            for i, t in enumerate(PERIODS)
            if t // 100 == year
        )

    for year in YEARS:
        total = kg(grid["same"], codes, year)
        share = kg(grid["same"], common, year)
        reported = sum(data[BR, year, k, CN]["netWgt"] for k in codes if (BR, year, k, CN) in data)
        checks[str(year)] = dict(
            dispatch_share=rate(float(share), float(total)),
            annual_export_error=rate(float(total - reported), float(reported)),
        )
    mirror = partners["exporters"]["suppliers"]["2025"]["net"]["mirror"]
    un = sum(data[BR, 2025, k, CN]["netWgt"] - data[BR, 2024, k, CN]["netWgt"] for k in common)
    original = Decimal(str(mirror["tonnes"]["reported_by_exporters"]))
    china = Decimal(str(mirror["tonnes"]["reported_by_china"]))
    difference = original - china
    if not difference:
        raise ValueError("No discrepancy")
    estimates = {}
    for name, scenario in grid.items():
        delta = kg(scenario, common, 2025) - kg(scenario, common, 2024)
        predicted = original + (delta - un) / 1000
        residual = predicted - china
        estimates[name] = dict(
            revised_change_tonnes=round(float(predicted), 3),
            gap_tonnes=round(float(residual), 3),
            absolute_gap_fraction=rate(float(abs(residual)), float(abs(difference))),
        )
    return {
        "calendar_years": checks,
        "common_routes": mirror["common"],
        "original_gap_tonnes": round(float(difference), 3),
        "methods": estimates,
    }


def reconciliation(root, codes, reporters, partners):
    grid = validate(root, codes)
    data, _ = partner_reports(root, codes, reporters)
    common = [
        k for k in codes if all((CN, y, k, BR) in data and (BR, y, k, CN) in data for y in YEARS)
    ]
    if BR not in reporters or not common:
        raise ValueError("Unverifiable annual reports")
    for k in common:
        for year in (2024, 2025):
            if (BR, year, k, 0) not in data:
                raise ValueError("Exporter coverage changed")
    seen = actual(root, codes)
    checks = {}
    for year in (2023, 2024):
        differences = []
        for k in common:
            subtotal = sum(seen.get((k, t), 0) for t in PERIODS if t // 100 == year)
            differences.append(subtotal - data[CN, year, k, BR]["netWgt"])
        checks[str(year)] = {
            "total_difference_kg": float(sum(differences)),
            "absolute_gap_kg": float(sum(map(abs, differences))),
            "strict": max(map(abs, differences)) <= 1,
        }
    if not checks["2024"]["strict"]:
        raise ValueError("Evaluation period does not reconcile")
    return {
        "goods": len(codes),
        "common_goods": len(common),
        "reconciliation": checks,
        "strict": all(item["strict"] for item in checks.values()),
        "monthly": month_test(grid, seen, common, checks["2023"]["absolute_gap_kg"]),
        "annual": annual(grid, data, codes, common, partners),
    }
