"""Machine cohorts, shared software advances and the implied purchases of physical capital."""

import argparse
import json
import logging
from fractions import Fraction
from pathlib import Path

from fleet import COUNTRIES, HERE, LEDGER, check_evidence, describe, observed

from data.evidence import read

RESULT = HERE / "vintage.json"
BASE = 1000
TARGET = 1065
GAIN = 200
HALF_STEP = 500
AGES = 12
CUTOFFS = (1, 3, 12)


def need(target, surviving, per_new):
    """Smallest nonnegative integer order, counting a delivery exactly at target."""
    if any(type(x) is not int or x < 0 for x in (target, surviving, per_new)) or not per_new:
        raise ValueError("Use nonnegative service ticks and positive new capacity")
    return max(0, (target - surviving + per_new - 1) // per_new)


def purchase(total, new, recent, *, target=TARGET, gain=GAIN, old_gain=0):
    """Recent contains the baseline final cohort. New orders have the recent technology."""
    if any(type(x) is not int or x < 0 for x in (total, new, recent, target, gain, old_gain)) or (
        not 0 < new <= recent <= total
    ):
        raise ValueError("Need an ordered recent share and nonnegative integer rates")
    survivor = BASE * (total - new) + gain * (recent - new) + old_gain * (total - recent)
    return need(target * total, survivor, BASE + gain)


def pct(n, d):
    return round(100 * n / d, 5)


def age_counts(x):
    """Newest first. Count the last three flows exactly and 2014–22 to the nearest 1,000."""
    return {
        c: list(reversed(x["installs_2023_25"][c]))
        + [1000 * k for k in reversed(x["annual_thousands"][c][:-3])]
        for c in COUNTRIES
    }


def bounds(v, k):
    radius = max(0, k - 3) * HALF_STEP
    return sum(v[:k]) - radius, sum(v[:k]) + radius


def age_tests(ages):
    c, u = (ages[key] for key in COUNTRIES)
    crosses = []
    for k in range(1, AGES):
        # Conservative because numerator and denominator can share cohorts.
        left = bounds(c, k)[0] * bounds(u, AGES)[0]
        right = bounds(u, k)[1] * bounds(c, AGES)[1]
        crosses.append(left - right)
    if min(crosses) <= 0:
        raise ValueError("Recheck the cross-products before relying on the age order")
    return crosses


def supplier(x):
    """Outer bounds only, ignoring dependence among rounded chart components."""
    z = x["annual_thousands"]
    # Combine exact national totals with two separately rounded series.
    out = {}
    for n in range(1, AGES + 1):
        d = 1000 * sum(z["CN_domestic"][-n:])
        f = 1000 * sum(z["CN_foreign"][-n:])
        lo, hi = bounds(age_counts(x)["CN"], n)
        if n == AGES:
            lo = hi = x["stock_2022_25"]["CN"][-1]
        if hi < d + f - 2 * n * HALF_STEP or lo > d + f + 2 * n * HALF_STEP:
            raise ValueError("Inconsistent country and supplier counts")
        out[str(n)] = [pct(d - n * HALF_STEP, hi), pct(d + n * HALF_STEP, lo)]
    return out


def home_interval(total, domestic, foreign):
    """Both supplier charts are rounded and have to partition the same exact total."""
    low = max(domestic * 1000 - HALF_STEP, total - foreign * 1000 - HALF_STEP, 0)
    high = min(domestic * 1000 + HALF_STEP, total - foreign * 1000 + HALF_STEP, total)
    if low > high:
        raise ValueError("Cannot reconcile the supplier groups")
    return [low, high]


def access(data, ages):
    """Stress an eligibility restriction tied to supplier group. No eligibility is observed."""
    c, u = [data["stock_2022_25"][k][-1] for k in COUNTRIES]
    n = ages["CN"][0]
    h = sum(ages["CN"][:3])
    t = sum(ages["US"][:3])
    raw = data["annual_thousands"]
    pairs = [list(z) for z in zip(raw["CN_domestic"][-3:], raw["CN_foreign"][-3:], strict=True)]
    annual = [
        home_interval(a, *p) for a, p in zip(data["installs_2023_25"]["CN"], pairs, strict=True)
    ]
    past = [x + y for x, y in zip(*annual[:2], strict=True)]
    suppliers = [x + y for x, y in zip(past, annual[2], strict=True)]
    tied = need(t * c, 0, u)
    enough = need((TARGET - BASE) * c, 0, GAIN)
    if not suppliers[-1] < tied < enough < h:
        raise ValueError("Recheck the order of the two thresholds")
    outputs = {
        "cn_domestic_2023_25": annual,
        "surviving_recent": past,
        "domestic_recent": suppliers,
        "match_us": tied,
        "supply_target": enough,
        "foreign_required": [
            {
                "target": z,
                "items": [z - d for d in reversed(suppliers)],
                "share_pct": [pct(z - d, h - d) for d in reversed(suppliers)],
            }
            for z in (tied, enough)
        ],
        "domestic_only_gain_pct": [pct(GAIN * d, BASE * c) for d in suppliers],
        "switch_new_to_match_us_pct": [pct(tied - d, n) for d in reversed(past)],
        "all_new_eligible_orders": [purchase(c, n, n + d) for d in reversed(past)],
    }
    certificate = {
        "brands": [v for p in pairs for v in p],
        "access": [*past, *suppliers, tied, enough, *outputs["all_new_eligible_orders"]],
    }
    return outputs, certificate


def classify(order, original):
    return "up" if order > original else "down" if order < original else "flat"


def scenario(total, new, recent):
    return {
        "recent_pct": pct(recent, total),
        "increase_to_hold_orders_pct": pct(GAIN * recent, BASE * total),
        "fixed_use": purchase(total, new, recent, target=BASE),
        "higher_use": purchase(total, new, recent),
    }


def cases(data, ages):
    tables = {}
    cert = {"inputs": [BASE, TARGET, BASE + GAIN, HALF_STEP, AGES, *CUTOFFS, 100, 6]}
    for c, name in zip(COUNTRIES, ("china", "usa"), strict=True):
        hist = ages[c]
        stock = data["stock_2022_25"][c][-1]
        if not bounds(hist, AGES)[0] <= stock <= bounds(hist, AGES)[1]:
            raise ValueError("Stock outside chart rounding range")
        fresh = hist[0]
        latest = sum(hist[:3])
        if fresh != data["installs_2023_25"][c][-1]:
            raise ValueError("Inconsistent baseline order")
        table = {
            str(k): scenario(stock, fresh, stock if k == AGES else sum(hist[:k])) for k in CUTOFFS
        }
        # Change the shape of the gain but keep the same service requirement.
        legacy = purchase(stock, fresh, latest, gain=0, old_gain=100)
        half = sum(hist[:6])
        retrofit = purchase(stock, fresh, half, gain=0, old_gain=GAIN)
        tables[c] = {
            "stock_minus_chart_sum": stock - sum(hist),
            "order": fresh,
            "higher_use_no_gain": purchase(stock, fresh, fresh, gain=0),
            "cases": table,
            "retrofit": retrofit,
            "retrofit_threshold_pct": pct(GAIN * (stock - half), BASE * stock),
            "retrofit_orders_bounds": [
                purchase(stock, fresh, h, gain=0, old_gain=GAIN) for h in bounds(hist, 6)
            ],
            "older_only": legacy,
            "older_only_threshold_pct": pct(100 * (stock - latest), BASE * stock),
        }
        cert[name] = hist
        cert[name + "_orders"] = [purchase(sum(hist), fresh, sum(hist[:k])) for k in CUTOFFS]
        cert[name + "_stock"] = [stock, fresh, latest, half]
        cert[name + "_published"] = [
            *(table[str(k)]["higher_use"] for k in CUTOFFS),
            legacy,
            retrofit,
        ]
    return tables, cert


def life_sensitivity(ages):
    """Retain the most recent L annual flows. This changes the baseline service target too."""
    out = {}
    for c, series in ages.items():
        out[c] = {}
        for life in range(3, AGES + 1):
            a, b = bounds(series, life)
            impact = [purchase(total, series[0], sum(series[:3])) for total in (a, b)]
            out[c][str(life)] = {
                "orders": impact,
                "direction": [classify(q, series[0]) for q in impact],
            }
    return out


def deployment_floor(stock, recent):
    """Minimum fraction of common 20% gains needed to avoid raising baseline orders."""
    return Fraction((TARGET - BASE) * stock, GAIN * recent)


def build(data):
    ages = age_counts(data)
    table, cert = cases(data, ages)
    eligibility, extra = access(data, ages)
    cert.update(extra)
    return {
        "observed": data,
        "comparison": describe(data),
        "certificates": cert,
        "scenarios": table,
        "eligibility": eligibility,
        "minimum_deployment_pct": {
            c: round(
                100 * float(deployment_floor(data["stock_2022_25"][c][-1], sum(ages[c][:3]))), 5
            )
            for c in COUNTRIES
        },
        "younger_cross_products": age_tests(ages),
        "supply_share_pct": supplier(data),
        "retirement_sensitivity": life_sensitivity(ages),
    }


def main():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    if args.write and not args.root:
        parser.error("Replaying the archives is required for a new comparison")
    docs = read(LEDGER)["documents"]
    if args.root:
        check_evidence(args.root, docs)
    result = build(observed(docs))
    if args.write:
        args.write.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    elif result != read(RESULT):
        raise ValueError("Recheck the vintage table and rounding assumptions")
    print("Compared 2 national fleets, 11 age cutoffs, 3 automotive years and 20 service lives.")


if __name__ == "__main__":
    main()
