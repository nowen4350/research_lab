"""Forecast and check nameplate-weighted confirmation against the original EIA snapshots."""

import argparse
import hashlib
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from inventory import due, observed
from ledger import HERE, digest, read, report

TRAIN = (2023, 2024, 2025)
TEST = 2026
MODELS = ("schedule", "history", "stage")
LOCK = "grid-lock.json"


def share(rows):
    kw = sum(r.plan.kw for r in rows)
    if not kw:
        raise ValueError("No training MW")
    return sum(r.plan.kw for r in rows if r.online) / kw


def fit(rows):
    return {
        "all": share(rows),
        **{
            stage: share([r for r in rows if r.plan.stage == stage])
            for stage in sorted({r.plan.stage for r in rows})
        },
    }


def predictions(plans, rates):
    out = {}
    for unit in plans:
        if unit.key in out:
            raise ValueError("Ambiguous generator")
        if unit.group != "storage":
            out[unit.key] = {
                "schedule": 1.0,
                "history": rates["all"],
                "stage": rates.get(unit.stage, rates["all"]),
            }
    if not out:
        raise ValueError("Empty forecast cohort")
    return out


def freeze(plans, rates, pred):
    lines = [(u.plant, u.code, u.kw, u.stage, pred[u.key]) for u in plans if u.key in pred]
    payload = json.dumps(sorted(lines), sort_keys=True, separators=(",", ":")).encode()
    return {
        "sha256": {
            f: digest(HERE / f)
            for f in (
                "grid-protocol.md",
                "grid-files.json",
                "inventory.py",
                "schedule.py",
                "ledger.py",
            )
        },
        "forecast_sha256": hashlib.sha256(payload).hexdigest(),
        "test_year": TEST,
        "generators": len(pred),
        "training_shares": {k: round(v, 8) for k, v in rates.items()},
        "forecast_mw": {
            name: round(sum(u.kw * pred[u.key][name] for u in plans if u.key in pred) / 1000, 3)
            for name in MODELS
        },
    }


def totals(rows):
    def mw(items):
        return sum(r.plan.kw for r in items) / 1000

    hit = [r for r in rows if r.online]
    return {
        "units": len(rows),
        "planned_mw": mw(rows),
        "operating_units": len(hit),
        "confirmed_mw": mw(hit),
        "by_original_month_mw": mw(r for r in hit if r.in_month),
        "earlier_year_mw": mw(r for r in hit if 0 < r.actual.year < r.plan.year),
        "reported_size_mw": sum(r.actual.kw for r in hit) / 1000,
        "retained_90pct_mw": mw(r for r in hit if 10 * r.actual.kw >= 9 * r.plan.kw),
        "other_mw": {
            category: mw(r for r in rows if r.category == category)
            for category in sorted({r.category for r in rows if not r.online})
        },
    }


def summarize(rows):
    cohort = [r for r in rows if r.plan.group != "storage"]
    return {
        "generation": totals(cohort),
        "by_source": {
            g: totals([r for r in rows if r.plan.group == g])
            for g in sorted({r.plan.group for r in rows})
        },
        "by_stage": {
            s: totals([r for r in cohort if r.plan.stage == s])
            for s in sorted({r.plan.stage for r in cohort})
        },
    }


def interval(paired):
    """Resample paired, summed kW and loss difference by plant."""
    if len(paired) < 2:
        raise ValueError("Fewer than two clusters")
    rng = random.Random(860)
    draws = []
    for _ in range(2000):
        numerator = 0.0
        kw = 0
        for weight, loss in rng.choices(paired, k=len(paired)):
            kw += weight
            numerator += loss
        draws.append(numerator / kw)
    draws.sort()
    return [draws[50], draws[1949]]


def score(rows, pred):
    rows = sorted(rows, key=lambda r: r.plan.key)
    if not rows or any(r.plan.group == "storage" for r in rows):
        raise ValueError("Expected a generation cohort")
    by_plant = defaultdict(lambda: defaultdict(float))
    forecasts = defaultdict(float)
    for row in rows:
        u = row.plan
        by_plant[u.plant]["kw"] += u.kw
        for name, prob in pred[u.key].items():
            by_plant[u.plant][name] += u.kw * (prob - int(row.online)) ** 2
            forecasts[name] += u.kw * prob
    kw = sum(r.plan.kw for r in rows)
    actual = sum(r.plan.kw for r in rows if r.online)
    losses = {k: sum(v[k] for v in by_plant.values()) / kw for k in MODELS}
    contrasts = {}
    verdict = True
    for base in ("history", "schedule"):
        low, high = interval([(v["kw"], v["stage"] - v[base]) for v in by_plant.values()])
        verdict = verdict and high < 0
        contrasts[base] = {
            "change": round(losses["stage"] - losses[base], 7),
            "interval": [round(low, 7), round(high, 7)],
        }
    return {
        "units": len(rows),
        "plants": len(by_plant),
        "planned_mw": kw / 1000,
        "confirmed_mw": actual / 1000,
        "brier": {k: round(v, 7) for k, v in losses.items()},
        "forecast_minus_confirmed_mw": {
            k: round((forecasts[k] - actual) / 1000, 3) for k in MODELS
        },
        "stage_minus": contrasts,
        "criterion_met": verdict,
    }


def prepare(root):
    past = {}
    history = []
    for year in TRAIN:
        print(f"Reading original {year} plan and status", file=sys.stderr, flush=True)
        rows = observed(root, year, due(root, year))
        history.extend(r for r in rows if r.plan.group != "storage")
        past[str(year)] = summarize(rows)
    rates = fit(history)
    plans = due(root, TEST)
    pred = predictions(plans, rates)
    return past, {r.plan.key for r in history}, plans, pred, freeze(plans, rates, pred)


def run(root, forecast_only=False):
    years, seen, plans, pred, lock = prepare(root)
    if forecast_only:
        return lock
    if lock != read(LOCK):
        raise ValueError("Forecast or definition changed before scoring")
    print("Verified predictions. Reading November 2026", file=sys.stderr, flush=True)
    final = observed(root, TEST, plans)
    years[str(TEST)] = summarize(final)
    primary = [r for r in final if r.plan.group != "storage"]
    return {
        "years": years,
        "test": score(primary, pred),
        "unseen_keys": score([r for r in primary if r.plan.key not in seen], pred),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--freeze", action="store_true")
    group.add_argument("--show", action="store_true")
    args = ap.parse_args()
    report(
        run(args.root, args.freeze),
        LOCK if args.freeze else "grid-results.json",
        args.freeze or args.show,
    )
