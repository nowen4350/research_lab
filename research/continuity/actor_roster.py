"""A repeated-game coverage test. No records identify actual agreements."""

from collections import Counter, defaultdict
from fractions import Fraction

from annual_mines import records
from declines import CELLS, fit, probability_loss
from sectors import cluster, num
from world import internal


def retention(now, future):
    """Same incumbents must survive the entire window. Additional IDs allowed."""
    if not now or not future:
        raise ValueError("Empty base or time window")
    retained = now.intersection(*future)
    union = set().union(*future)
    return {
        "n": 1,
        "same": int(all(s == now for s in future)),
        "all": int(now <= retained),
        "any": int(bool(retained)),
        "entrant": int(bool(union - now)),
        "absent_in_window": int(any(not s for s in future)),
    }


def transitions(panel, horizon=1):
    counts = defaultdict(Counter)
    for (year, code), now in sorted(panel.items()):
        if year < 2014 or year + horizon > 2025:
            continue
        future = [panel.get((year + k, code), set()) for k in range(1, horizon + 1)]
        rates = retention(now, future)
        counts["single" if len(now) == 1 else "multiple"].update(rates)
        counts["total"].update(rates)
    if horizon == 1:
        for values in counts.values():
            values["disjoint_nonempty"] = values["n"] - values["any"] - values["absent_in_window"]
            values["overlap_changed"] = values["any"] - values["same"]
    return counts


def pairs(panel, continued):
    for (year, code), now in sorted(panel.items()):
        if year < 1947 or year > 2024:
            continue
        after = panel.get((year + 1, code), set())
        if continued and not after:
            continue
        before = panel.get((year - 1, code), set())
        yield year + 1, code, str(int(len(now) > 1)) + str(int(now == before)), int(now == after)


def score(panel, continued=False):
    counts = {part: {k: [0, 0, 0] for k in CELLS} for part in ("train", "test")}
    data = list(pairs(panel, continued))
    for target, _, cell, y in data:
        counts["train" if target <= 2014 else "test"][cell][y] += 1
    models = fit(counts["train"])
    a, b, delta, _ = probability_loss(counts["test"], models)
    blocks = defaultdict(lambda: [Fraction(), 0])
    for target, code, cell, y in data:
        if target < 2015:
            continue
        p, q = models[cell]
        blocks[code][0] += (p - y) ** 2 - (q - y) ** 2
        blocks[code][1] += 1
    n = sum(v[1] for v in blocks.values())
    total = sum(v[0] for v in blocks.values())
    if n == 0 or total / n != delta:
        raise ValueError("Empty or mismatched support")
    removed = [(total - s) / (n - k) for s, k in blocks.values() if k < n]
    ok = (
        n >= 100
        and len(blocks) >= 10
        and all(sum(c) >= 5 for part in counts.values() for c in part.values())
    )
    status = ("pass" if delta > 0 else "fail") if ok else "open"
    return {
        "decision": status,
        "counts": counts,
        "models": {k: list(map(str, v)) for k, v in models.items()},
        "rows": n,
        "baseline": num(a),
        "augmented": num(b),
        "gain": num(delta),
        "exact_gain": str(delta),
        "equal_weight": num(sum(s / k for s, k in blocks.values()) / len(blocks)),
        "cluster": cluster(blocks) if removed else None,
        "omitted": {
            "positive": sum(d > 0 for d in removed),
            "total": len(removed),
            "limits": [num(min(removed)), num(max(removed))] if removed else None,
        },
    }


def build(root):
    dyads = records(root, "dyadic")[0]
    if (min(int(r["year"]) for r in dyads), max(int(r["year"]) for r in dyads)) != (1946, 2025):
        raise ValueError("Recheck dates")
    panel = internal(dyads)
    return {
        "one": transitions(panel),
        "three": transitions(panel, 3),
        "primary": score(panel),
        "conditional": score(panel, True),
    }
