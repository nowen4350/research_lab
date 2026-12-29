"""Faster observations, rank intervals and adverse event benchmarks, all prequential."""

import json
import math
from statistics import median

from trade_forecast_data import (
    CLASSES,
    FUTURE,
    HERE,
    ROOT,
    check,
    cutoff,
    encode,
    pretty,
    sha,
    ym,
)
from trade_forecast_early import LEDGER, preliminary, timely
from trade_forecast_lock import LOCK, predictions_bytes
from trade_forecast_model import (
    CHALLENGE,
    PRIMARY,
    START_PREDICTIONS,
    available,
    event_counts,
    events,
    interval,
    recent,
)

NEW = ("early", "raw", "older", "ranked")
EVENT_ALTERNATIVES = ("independent", "smooth", "early", "never")
SUPPLEMENT = HERE / "trade_forecast_challenge_lock.json"
PERIODS = {"primary": PRIMARY, "challenge": CHALLENGE}


def smoothed(series):
    weights = [2 ** (-i / 3) for i in range(12)]
    return round(math.sumprod(weights, series[-12:][::-1]) / sum(weights))


def candidates(history, reports, t):
    """One extra release, no extra release, or one fewer. Prices never enter this fit."""
    levels = [[row.tonnes[j] for row in history[-13:]] for j in range(6)]
    result = {
        "median6": [round(recent(history, j)) for j in range(6)],
        "smooth": [smoothed(y) for y in levels],
        "older": [smoothed(y[:-1]) for y in levels],
    }
    if history[-1].t != t - 3 or not timely(reports, t):
        result["raw"] = result["early"] = result["smooth"]
        return result, None
    pairs = [u for u in range(len(history)) if u in reports and reports[u].usable < cutoff(t)][-24:]
    check(len(pairs) == 24, "Need 24 matured preliminary-final pairs")
    report = reports[t - 2]
    result["raw"], result["early"] = [], []
    for j, y in enumerate(levels):
        factor = median(history[u].tonnes[j] / reports[u].tonnes[j] for u in pairs)
        result["raw"].append(smoothed(y + [report.tonnes[j]]))
        result["early"].append(smoothed(y + [report.tonnes[j] * factor]))
    return result, report.usable.isoformat()


def radius(errors, coverage):
    rank = math.ceil((len(errors) + 1) * coverage)
    check(1 <= rank <= len(errors), "Insufficient rank history")
    return math.exp(sorted(errors)[rank - 1])


def band(point, factor):
    return [round(point / factor), round(point * factor)]


def ranked(point, errors):
    a, b = band(point, radius(errors, 0.50))
    low, high = band(point, radius(errors, 0.80))
    return [low, a, point, b, high]


def path_counts(paths, prior, independent=False):
    if not independent:
        return event_counts(events(path, prior) for path in paths)
    return event_counts(events(left[:3] + right[3:], prior) for left in paths for right in paths)


def new_forecast(history, t, past, used):
    k = history[-1].t
    resolved = range(k - 35, k + 1)
    check(resolved.start >= START_PREDICTIONS, "Need 36 mature origins")
    quantities = {}
    counts = {"never": [0, 0, 36]}
    prior = history[t - 12].tonnes
    for method, current in past[t].items():
        ratios = [[history[u].tonnes[j] / past[u][method][j] for u in resolved] for j in range(6)]
        if method in NEW:
            quantities[method] = {
                name: interval(current[j], ratios[j]) for j, name in enumerate(CLASSES)
            }
        if method == "early":
            absolute = [[abs(math.log(v)) for v in col] for col in ratios[:3]]
            quantities["ranked"] = {
                name: ranked(current[j], absolute[j]) for j, name in enumerate(CLASSES)
            }
            maximum = [max(row) for row in zip(*absolute, strict=True)]
            joint_radius = radius(maximum, 0.80)
            simultaneous = {name: band(current[j], joint_radius) for j, name in enumerate(CLASSES)}
        if method in ("median6", "smooth", "early"):
            paths = [
                [x * r for x, r in zip(current, path, strict=True)]
                for path in zip(*ratios, strict=True)
            ]
            if method == "median6":
                counts["independent"] = [*path_counts(paths, prior, True), len(paths) ** 2]
                counts["paired"] = [*path_counts(paths, prior), len(paths)]
            else:
                counts[method] = [*path_counts(paths, prior), len(paths)]
    return {
        "target": ym(t),
        "preliminary_usable": used,
        "quantiles": quantities,
        "joint80": simultaneous,
        "events_down_offset_n": counts,
        "smooth_check": past[t]["smooth"][:3],
    }


def generate(panel, reports, targets):
    check(
        targets and min(targets) >= PRIMARY.start and list(targets) == sorted(set(targets)),
        "Eligible challenge dates required",
    )
    past, results = {}, []
    for t in range(START_PREDICTIONS, max(targets) + 1):
        prefix = available(panel, t)
        past[t], used = candidates(prefix, reports, t)
        if t in targets:
            results.append(new_forecast(prefix, t, past, used))
    return results


def validate_new(base, extra):
    check(base["target"] == extra["target"], "Mismatched comparison month")
    date = extra["preliminary_usable"]
    if date:
        check(base["last_release"] <= date < base["cutoff_et"], "Late observation")
    forecasts = extra["quantiles"]
    check(set(forecasts) == set(NEW), "Missing supplemental forecasts")
    for j, product in enumerate(CLASSES):
        baseline = base["q10_25_50_75_90"]["smooth"][product][2]
        check(baseline == extra["smooth_check"][j], "Different smoothing rules")
        if not date:
            check(
                forecasts["early"][product][2] == forecasts["raw"][product][2] == baseline,
                "Missed fallback",
            )
        for key in NEW:
            values = forecasts[key][product]
            check(len(values) == 5 and min(values) >= 0 and values == sorted(values), "Quantiles")
        early = forecasts["early"][product]
        ranking = forecasts["ranked"][product]
        low, high = extra["joint80"][product]
        check(early[2] == ranking[2] and low <= ranking[0] <= ranking[-1] <= high, "Joint band")
    counts = extra["events_down_offset_n"]
    check(set(counts) == {*EVENT_ALTERNATIVES, "paired"}, "Missing supplemental events")
    check(counts["paired"] == [*base["down_offset_counts"]["paired"], 36], "Paired paths changed")
    for name, (down, offset, n) in counts.items():
        check(n == (36**2 if name == "independent" else 36) and 0 <= offset <= down <= n, "Events")


def pins():
    return {
        path.name: sha(path.read_bytes())
        for path in (
            LOCK,
            LEDGER,
            HERE / "trade_forecast_challenge_protocol.md",
            HERE / "trade_forecast_early.py",
            HERE / "trade_forecast_challenge.py",
        )
    }


def regenerate_new(panel, reports, base_rows, prospective):
    targets = [*PRIMARY, *CHALLENGE, FUTURE]
    rows = dict(zip(targets, generate(panel, reports, targets), strict=True))
    lock = {"files": pins(), "history": {}, "january_2027": rows[FUTURE]}
    lock["january_2027_sha256"] = sha(encode(rows[FUTURE]))
    validate_new(prospective, rows[FUTURE])
    split = {}
    for name, period in PERIODS.items():
        values = [rows[t] for t in period]
        for base, row in zip(base_rows[name], values, strict=True):
            validate_new(base, row)
        lock["history"][name] = {
            "origins": len(values),
            "preliminary_used": sum(bool(row["preliminary_usable"]) for row in values),
            "predictions_sha256": sha(predictions_bytes(values)),
        }
        split[name] = values
    return lock, split


def public_new(prospective):
    pinned = json.loads(SUPPLEMENT.read_bytes())
    check(pinned["files"] == pins(), "Supplementary inputs or method changed")
    future = pinned["january_2027"]
    check(sha(encode(future)) == pinned["january_2027_sha256"], "Supplementary call changed")
    validate_new(prospective, future)
    return pinned


def verify_new(panel, base_rows, prospective, root=ROOT, raw=False):
    directory = root.parent / "preliminary"
    pinned = public_new(prospective)
    reports = preliminary(directory, raw)
    generated, split = regenerate_new(panel, reports, base_rows, prospective)
    check(
        pretty(generated) == SUPPLEMENT.read_bytes() and generated == pinned,
        "Supplementary digest mismatch",
    )
    for name, rows in split.items():
        (directory / "work" / f"{name}.jsonl").write_bytes(predictions_bytes(rows))
    return split
