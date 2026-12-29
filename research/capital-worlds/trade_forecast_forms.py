"""Forecast actual product groups directly, or allocate the frozen class forecasts."""

import json
import math
from statistics import mean, median

from trade_forecast_challenge import PERIODS, SUPPLEMENT, smoothed
from trade_forecast_data import CLASSES, FUTURE, HERE, LAST, check, cutoff, encode, pretty, sha, ym
from trade_forecast_forms_data import GOODS, LEDGER
from trade_forecast_lock import LOCK, predictions_bytes
from trade_forecast_model import log_ratio, quantile

WARM = 110  # March 2020
TEST = range(132, LAST + 1)  # January 2022 to October 2026
DIRECT = ("direct", "last", "median6", "trend", "seasonal")
ALL = (*DIRECT, "fast", "allocate_pooled", "allocate_smooth")
FORM_LOCK = HERE / "trade_forecast_forms_lock.json"


def form_points(known, t, base, preliminary):
    """Only the last 12 released finals and one optional preliminary can enter."""
    h = base["h"]
    check(len(known) == 12 and 3 <= h <= 9, "Product window")
    check(base["target"] == ym(t) and base["last_month"] == ym(t - h), "Parent vintage")
    result = {key: {} for key in ALL}
    scales = {}
    for parent, (name, (kind, group, _)) in zip(CLASSES, GOODS.items(), strict=True):
        key = kind, group
        y = [row[key][0] for row in known]
        total = sum(v[0] for row in known for (steel, _), v in row.items() if steel == kind)
        check(0 <= sum(y) <= total and total > 0, "Product share")
        scales[name] = sum(y)
        recent = mean(y[-3:]) + 1000
        growth = log_ratio(recent, mean(y[-6:-3]) + 1000, math.log(2))
        result["trend"][name] = max(0, round(recent * math.exp(growth * (h + 1) / 6) - 1000))
        result["direct"][name] = smoothed(y)
        result["median6"][name] = round(median(y[-6:]))
        result["last"][name] = y[-1]
        result["seasonal"][name] = y[h - 1]  # window starts at t-h-11
        latest = [*y, preliminary[key][0]] if preliminary is not None else y
        result["fast"][name] = smoothed(latest)
        for method in ("pooled", "smooth"):
            parent_kg = 1000 * base["q10_25_50_75_90"][method][parent][2]
            result["allocate_" + method][name] = round(parent_kg * sum(y) / total)
    return result, scales


def bounds(point, ratios):
    check(18 <= len(ratios) <= 36, "Product calibration count")
    sorted_ratios = sorted(ratios)
    a, b, c, d = [
        max(0, round((point + 1000) * quantile(sorted_ratios, p) - 1000))
        for p in (0.10, 0.25, 0.75, 0.90)
    ]
    return [min(point, a), min(point, b), point, max(point, c), max(point, d)]


def generate_forms(final, early, base_by_t, extra_by_t, through=FUTURE):
    past, results = {}, []
    for t in range(WARM, through + 1):
        if t > LAST and t != FUTURE:
            continue
        base = base_by_t[t]
        used = extra_by_t[t]["preliminary_usable"]
        k = t - base["h"]
        check(k >= 107 and base["last_release"] < cutoff(t).isoformat(), "2019 not yet available")
        check(not used or used < cutoff(t).isoformat(), "Early detail not yet available")
        known = [final[i] for i in range(k - 11, k + 1)]
        past[t], scales = form_points(known, t, base, early[t - 2] if used else None)
        if t < TEST.start:
            continue
        resolved = range(max(WARM, k - 35), k + 1)
        quantiles = {}
        for method in ALL:
            quantiles[method] = {}
            for name, (kind, group, _) in GOODS.items():
                ratios = [
                    (final[u][kind, group][0] + 1000) / (past[u][method][name] + 1000)
                    for u in resolved
                ]
                quantiles[method][name] = bounds(past[t][method][name], ratios)
        results.append(
            {
                "target": ym(t),
                "last_month": ym(k),
                "preliminary_usable": used,
                "calibration_n": len(resolved),
                "scale_12m_kg": scales,
                "q_kg": quantiles,
            }
        )
    return results


def pins():
    files = (
        LOCK,
        SUPPLEMENT,
        LEDGER,
        HERE / "trade_forecast_forms_protocol.md",
        HERE / "trade_forecast_forms.py",
        HERE / "trade_forecast_forms_data.py",
    )
    return {file.name: sha(file.read_bytes()) for file in files}


def calendar_map(rows, future):
    mapping = {FUTURE: future}
    for split, period in PERIODS.items():
        mapping.update(zip(period, rows[split], strict=True))
    return mapping


def regenerate_forms(final, early, base_rows, extra_rows, future, supplement):
    base = calendar_map(base_rows, future)
    extra = calendar_map(extra_rows, supplement)
    rows = generate_forms(final, early, base, extra)
    prospective = rows.pop()
    check([r["target"] for r in rows] == [ym(t) for t in TEST], "Product months")
    return {
        "files": pins(),
        "origins": len(rows),
        "cells": len(rows) * len(GOODS),
        "early_months": sum(bool(r["preliminary_usable"]) for r in rows),
        "predictions_sha256": sha(predictions_bytes(rows)),
        "january_2027": prospective,
        "january_2027_sha256": sha(encode(prospective)),
        "supplementary_point": "direct",
        "unit": "reported kilograms, imports for consumption from China",
    }, rows


def public_forms():
    lock = json.loads(FORM_LOCK.read_bytes())
    check(lock["files"] == pins(), "Product definition changed")
    check(lock["origins"] == len(TEST) and lock["cells"] == 3 * len(TEST), "Product denominator")
    future = lock["january_2027"]
    check(sha(encode(future)) == lock["january_2027_sha256"], "Product call changed")
    check(future["target"] == ym(FUTURE) and set(future["q_kg"]) == set(ALL), "Product call")
    for forecast in future["q_kg"].values():
        check(set(forecast) == set(GOODS), "Product set")
        for q in forecast.values():
            check(q == sorted(q) and min(q) >= 0 and len(q) == 5, "Product interval")
    return lock


def verify_forms(final, early, base_rows, extra_rows, future, supplement):
    lock, rows = regenerate_forms(final, early, base_rows, extra_rows, future, supplement)
    check(
        lock == public_forms() and pretty(lock) == FORM_LOCK.read_bytes(), "Product digest mismatch"
    )
    return rows
