"""Rolling point fits and predictive intervals. No test scoring in this module."""

import calendar
import math
from collections.abc import Callable, Sequence
from functools import cache
from statistics import mean, median

from trade_forecast_data import CLASSES, Report, check, cutoff, month, ym

SIMPLE = ("seasonal", "last", "trend", "smooth", "median6")
METHODS = (*SIMPLE, "pooled", "no_economics")
START_PREDICTIONS = 48  # January 2015
DEVELOP = range(72, 108)  # January 2017 through December 2019
PRIMARY = range(108, 168)  # January 2020 through December 2024
CHALLENGE = range(168, 190)  # January 2025 through October 2026
HISTORY = Sequence[Report]


def available(history: HISTORY, t: int):
    """Only a contiguous prefix can reach the model, including during shutdowns."""
    end = min(t - 2, len(history))
    while end and history[end - 1].release >= cutoff(t):
        end -= 1
    rows = history[:end]
    check(rows and rows[-1].t == end - 1, "Missing report")
    check(all(r.t == j and r.release < cutoff(t) for j, r in enumerate(rows)), "Unsafe prefix")
    return rows


def log_ratio(a, b, limit=1.5):
    return max(-limit, min(limit, math.log(a / b)))


@cache
def weekdays(t):
    d = month(t)
    return sum(
        day.weekday() < 5 and day.month == d.month
        for day in calendar.Calendar().itermonthdates(d.year, d.month)
    )


def recent(history, j):
    return median(row.tonnes[j] for row in history[-6:])


def simple(history, t, j):
    y = [row.tonnes[j] for row in history[-12:]]
    growth = log_ratio(sum(y[-3:]), sum(y[-6:-3]), math.log(2))
    h = t - history[-1].t
    weights = [2 ** (-i / 3) for i in range(12)]
    return {
        "seasonal": history[t - 12].tonnes[j],
        "last": y[-1],
        "trend": mean(y[-3:]) * math.exp(growth * (h + 1) / 6),
        "smooth": math.sumprod(weights, y[::-1]) / sum(weights),
        "median6": recent(history, j),
    }


def features(history, t, j, economics):
    """All economic inputs are lagged. Only the target calendar is known in advance."""
    k = history[-1].t
    base = recent(history, j)
    a, b = history[-3:], history[-15:-12]
    q = sum(r.tonnes[j] for r in a)
    last_year = sum(r.tonnes[j] for r in b)
    angle = math.tau * (t % 12) / 12
    x = [
        1.0,
        log_ratio(history[-1].tonnes[j], base),
        log_ratio(q, sum(r.tonnes[j] for r in history[-6:-3])),
        log_ratio(q, last_year),
        log_ratio(history[t - 12].tonnes[j], base),
        log_ratio(weekdays(t), mean(weekdays(i) for i in range(k - 5, k + 1))),
        math.sin(angle),
        math.cos(angle),
    ]
    if economics:

        def unit_value(rows, i):
            return sum(r.usd_k[i] for r in rows) / sum(r.tonnes[i] for r in rows)

        x.extend(
            (
                log_ratio(sum(r.tonnes[j + 3] for r in a), sum(r.tonnes[j + 3] for r in b)),
                log_ratio(sum(sum(r.tonnes) for r in a), sum(sum(r.tonnes) for r in b)),
                log_ratio(
                    unit_value(a, j) / unit_value(a, j + 3), unit_value(b, j) / unit_value(b, j + 3)
                ),
            )
        )
    # Common coefficients followed by the three class deviations.
    return x + [0.0] * (j * len(x)) + x + [0.0] * ((2 - j) * len(x))


def ridge(rows, labels, penalties):
    """Solve the positive definite normal equations by Cholesky in the locked stdlib."""
    columns = list(zip(*rows, strict=True))
    n = len(columns)
    check(n == len(penalties) and min(penalties) > 0, "Invalid ridge penalties")
    lower = []
    forward = []
    for i, col in enumerate(columns):
        row = []
        for j in range(i):
            residual = math.sumprod(col, columns[j]) - math.sumprod(row, lower[j][:j])
            row.append(residual / lower[j][j])
        diagonal = math.sqrt(math.sumprod(col, col) + penalties[i] - math.sumprod(row, row))
        forward.append((math.sumprod(col, labels) - math.sumprod(row, forward)) / diagonal)
        lower.append([*row, diagonal])
    fit = [0.0] * n
    for i in reversed(range(n)):
        adjustment = math.fsum(lower[j][i] * fit[j] for j in range(i + 1, n))
        fit[i] = (forward[i] - adjustment) / lower[i][i]
    return fit


def pooled(history, t, economics):
    k = history[-1].t
    h = t - k
    rows, labels = [], []
    for u in range(max(24, k - 59), k + 1):
        prefix = history[: u - h + 1]
        for j in range(3):
            rows.append(features(prefix, u, j, economics))
            labels.append(math.log(history[u].tonnes[j] / recent(prefix, j)))
    width = len(rows[0]) // 4
    fit = ridge(rows, labels, [2] * width + [8] * (3 * width))
    return [
        recent(history, j) * math.exp(math.sumprod(features(history, t, j, economics), fit))
        for j in range(3)
    ]


def points(history, t):
    check(3 <= t - history[-1].t <= 9, "Unsupported gap")
    values = [simple(history, t, j) for j in range(3)]
    answers = {method: [v[method] for v in values] for method in SIMPLE}
    answers["pooled"] = pooled(history, t, True)
    answers["no_economics"] = pooled(history, t, False)
    answers["median6"].extend(recent(history, j) for j in range(3, 6))
    return {name: [round(p) for p in levels] for name, levels in answers.items()}


def quantile(sorted_values, probability):
    index = probability * (len(sorted_values) - 1)
    low, high = math.floor(index), math.ceil(index)
    a, b = sorted_values[low], sorted_values[high]
    return a + (index - low) * (b - a)


def interval(point, ratios):
    check(point > 0 and 18 <= len(ratios) <= 36, "Insufficient calibration")
    scale = sorted(ratios)
    a, b, c, d = (round(point * quantile(scale, p)) for p in (0.10, 0.25, 0.75, 0.90))
    return [min(a, point), min(b, point), point, max(c, point), max(d, point)]


def events(tons, prior):
    down = sum(tons[:3]) < sum(prior[:3])
    return int(down), int(down and sum(tons) >= sum(prior))


def event_counts(rows):
    return [sum(col) for col in zip(*rows, strict=True)]


def forecast(history, t, past):
    k = history[-1].t
    resolved = range(max(START_PREDICTIONS, k - 35), k + 1)
    current = past[t]

    def ratios(method, j):
        return [history[u].tonnes[j] / past[u][method][j] for u in resolved]

    forecasts = {
        method: {
            product: interval(values[j], ratios(method, j)) for j, product in enumerate(CLASSES)
        }
        for method, values in current.items()
    }
    prior = history[t - 12].tonnes
    simulated = [
        [point * ratio for point, ratio in zip(current["median6"], path, strict=True)]
        for path in zip(*(ratios("median6", j) for j in range(6)), strict=True)
    ]
    return {
        "target": ym(t),
        "cutoff_et": cutoff(t).isoformat(),
        "last_month": ym(k),
        "last_release": history[-1].release.isoformat(),
        "h": t - k,
        "calibration_n": len(resolved),
        "prior_year_tonnes": list(prior),
        "scale_12m_sum": [sum(row.tonnes[j] for row in history[-12:]) for j in range(3)],
        "q10_25_50_75_90": forecasts,
        "down_offset_counts": {
            "paired": event_counts(events(path, prior) for path in simulated),
            "frequency": event_counts(
                events(history[u].tonnes, history[u - 12].tonnes) for u in resolved
            ),
        },
    }


def predict(history: HISTORY, targets: Sequence[int], extra: Callable | None = None):
    """Recreate every prior forecast for calibration. Only requested origins are returned."""
    check(targets and min(targets) >= DEVELOP.start, "No eligible origins")
    check(sorted(set(targets)) == list(targets), "Repeated or out-of-order origins")
    past, result = {}, []
    for t in range(START_PREDICTIONS, max(targets) + 1):
        prefix = available(history, t)
        past[t] = points(prefix, t)
        if extra:
            additions = extra(prefix, t)
            check(past[t].keys().isdisjoint(additions), "Cannot overwrite a locked forecast")
            past[t].update(additions)
        if t in targets:
            result.append(forecast(prefix, t, past))
    return result
