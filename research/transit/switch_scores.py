"""Compare frozen reservations and bound paired differences under missing labels."""

import json

from dispatch import FEE, read
from flights import DESTINATIONS, HERE, ROOT
from switches import NAMES, WEIGHTS, category, prepare, value

OTHERS = ("value", "near", "random", "schedule")
ALL = ("calibrated", *OTHERS)


def difference(weight, model, signal, late):
    """Known gain including fee and extra endpoints for unobserved arrivals."""
    idx = category(model, signal, late)
    known = weight * ((WEIGHTS[idx] if idx < 5 else 0) - FEE)
    if signal is None or late is not None:
        return known, 0, 0
    delta = weight * (model["response"][signal] - model["default"])
    return known, min(3 * delta, -delta), max(3 * delta, -delta)


def summary(v):
    return {k: round(float(n), 4) for k, n in zip(NAMES, v, strict=True)} | {
        "gross": round(float(value(v)), 4)
    }


def evaluate(plan, dep, arr):
    rows = plan["reservations"]
    if rows.keys() != dep.keys() or rows.keys() != arr.keys():
        raise ValueError("Service mismatch")
    totals = {p: [0] * 5 for p in ALL}
    slots = dict.fromkeys(ALL, 0)
    predictions = {p: [0] * 5 for p in ("direction", "original")}
    margins = {d: {p: [0, 0, 0] for p in OTHERS} for d in DESTINATIONS}
    counts = dict.fromkeys(DESTINATIONS, 0)
    for k, r in rows.items():
        dest = k.split("/")[2]
        counts[dest] += 1
        model = plan["rules"][r["context"]]
        idx = category(model, dep[k], arr[k])
        for p in ALL:
            w = r.get(p, 0)
            slots[p] += w
            if idx < 5:
                totals[p][idx] += w
            if p in OTHERS:
                diff = difference(r["calibrated"] - w, model, dep[k], arr[k])
                for j, val in enumerate(diff):
                    margins[dest][p][j] += val
        if r["calibrated"]:
            for p in predictions:
                for j, x in enumerate(r[p]):
                    predictions[p][j] += x
    if len({slots[p] for p in ALL[:-1]}) != 1 or min(counts.values()) <= 0:
        raise ValueError("Incomplete test or unequal budgets")
    tests = {}
    for omit in ("none", *sorted(counts)):
        n = len(rows) - counts.get(omit, 0)
        tests[omit] = {"n": n}
        for p in OTHERS:
            terms = [m[p] for d, m in margins.items() if d != omit]
            known, lo, hi = map(sum, zip(*terms, strict=True))
            tests[omit][p] = [round(float(100 * (known + e) / n), 6) for e in (0, lo, hi)]
    return {
        "no_signal": sum(x is None for x in dep.values()),
        "signal_without_label": sum(dep[k] is not None and arr[k] is None for k in rows),
        "expected_on_calibrated": {p: summary(v) for p, v in predictions.items()},
        "actual": {
            p: summary(v) | {"net": round(float(value(v) - slots[p] * FEE), 4)}
            for p, v in totals.items()
        },
        "advantage_per_100_by_omission": tests,
    }


def score(root):
    plan, lock = prepare(root)
    if lock != json.loads((HERE / "switch-lock.json").read_bytes()):
        raise ValueError("Forecast lock changed")
    return observe(root, plan, lock)


def observe(root, plan, lock):
    inputs = []
    for key in ("departures", "arrivals"):
        data, h = read(root / "transfer", key)
        if h != lock["partitions"][key]:
            raise ValueError("Observation changed")
        inputs.append(data)
    return evaluate(plan, *inputs)


if __name__ == "__main__":
    print(json.dumps(score(ROOT), indent=2))
