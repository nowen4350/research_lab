"""Frozen two-flag forecasts. Equal weights per national series and year."""

from collections import Counter, defaultdict
from fractions import Fraction

from annual_mines import conflicts, mines, risk_set

CELLS = ("00", "01", "10", "11")


def rate(pair):
    return Fraction(pair[1] + 1, sum(pair) + 2)


def fit(training):
    pooled = {
        prior: rate([sum(training[prior + c][i] for c in "01") for i in (0, 1)]) for prior in "01"
    }
    return {k: (pooled[k[0]], rate(training[k][:2])) for k in CELLS}


def probability_loss(test, models):
    """Difference is baseline minus augmented. Extremes assign only missing outcomes."""
    total = sum(r[0] + r[1] for r in test.values())
    if not total:
        raise ValueError("Empty test")
    losses = [Fraction(0), Fraction(0)]
    bounds = [Fraction(0), Fraction(0)]
    for cell, (ok, drop, missing) in test.items():
        base, plus = models[cell]
        for j, p in enumerate((base, plus)):
            losses[j] += ok * p * p + drop * (1 - p) ** 2
        gap = [(base - k) ** 2 - (plus - k) ** 2 for k in (0, 1)]
        bounds[0] += missing * min(gap)
        bounds[1] += missing * max(gap)
    delta = losses[0] - losses[1]
    all_n = total + sum(v[2] for v in test.values())
    return (
        losses[0] / total,
        losses[1] / total,
        delta / total,
        [(delta + b) / all_n for b in bounds],
    )


def compare(rows, flag, lag=1, percent=20, full=False, frozen=None):
    counts = {part: {key: [0, 0, 0] for key in CELLS} for part in ("train", "test")}
    nations = [set(), set()]
    support = [0, 0]
    for iso, gw, _, year, prev_drop, qty, prev in rows:
        part = "train" if year <= 2014 else "test"
        marked = int((year - lag, gw) in flag)
        cell = str(int(prev_drop)) + str(marked)
        status = 2 if qty is None else int(100 * qty <= (100 - percent) * prev)
        counts[part][cell][status] += 1
        if part == "test" and status != 2:
            support[marked] += 1
            nations[marked].add(iso)
    models = fit(counts["train"]) if frozen is None else frozen
    if not sum(sum(x[:2]) for x in counts["train"].values()):
        raise ValueError("Empty training data")
    a, b, delta, bounds = probability_loss(counts["test"], models)
    actual = list(map(len, nations))
    label = "open" if min(support) < 100 or min(actual) < 5 else ("pass" if delta > 0 else "fail")
    out = {
        "observed": support,
        "countries": actual,
        "baseline": round(float(a), 9),
        "augmented": round(float(b), 9),
        "gain": round(float(delta), 9),
    }
    if full:
        out.update(
            decision=label,
            counts=counts,
            models={k: [str(p) for p in v] for k, v in models.items()},
            missing_bounds=[round(float(v), 9) for v in bounds],
            exact_gain=str(delta),
        )
    return out


def sensitivity(rows, flag, result, frozen=None):
    """Delete one test block at a time with the fitted probabilities unchanged."""
    models = fit(result["counts"]["train"]) if frozen is None else frozen
    loss = defaultdict(Counter)
    number = defaultdict(Counter)
    for iso, gw, table, year, prev_drop, qty, prev in rows:
        if year < 2015 or qty is None:
            continue
        cell = str(int(prev_drop)) + str(int((year - 1, gw) in flag))
        a, b = models[cell]
        y = int(5 * qty <= 4 * prev)
        delta = (a - y) ** 2 - (b - y) ** 2
        for kind, key in (("country", iso), ("year", year), ("table", table)):
            number[kind][key] += 1
            loss[kind][key] += delta
    out = {}
    for kind, blocks in loss.items():
        total = sum(blocks.values())
        count = sum(number[kind].values())
        if total / count != Fraction(result["exact_gain"]):
            raise ValueError("Risk arithmetic changed")
        removed = [(total - cost) / (count - number[kind][key]) for key, cost in blocks.items()]
        out[kind] = {
            "blocks": len(blocks),
            "positive": sum(x > 0 for x in removed),
            "min": round(float(min(removed)), 9),
            "max": round(float(max(removed)), 9),
        }
    return out


def build(root):
    actors, flags = conflicts(root)
    panel, stats = mines(root)
    rows = list(risk_set(panel))
    main = flags["internal"]
    test = compare(rows, main, full=True)
    checks = {k: compare(rows, v) for k, v in flags.items() if k != "internal"}
    checks.update(
        {
            "same year": compare(rows, main, 0),
            "one year ahead": compare(rows, main, -1),
            "10%": compare(rows, main, percent=10),
            "30%": compare(rows, main, percent=30),
        }
    )
    return {
        "coverage": actors,
        "archive": stats,
        "primary": test,
        "diagnostics": checks,
        "omitting": sensitivity(rows, main, test),
    }
