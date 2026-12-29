"""Exploratory probability bounds. All marks and misses were already known.

Hold a seller's marginal probability on each request fixed. How much of a
triple-count miss can be explained by dependence rather than bad marginals?
"""

from collections import defaultdict
from math import fsum, isfinite, prod


def upper_tail(marginals, threshold):
    """Sharp sup Pr(sum >= threshold) with arbitrary dependence.

    For decreasing probabilities discard the largest j and use Markov on the
    rest. The minimizing j also supplies an attaining mixture. On a hit set
    the first j indicators to one and randomize the rest at fixed sum k-j.
    On a miss select only among the first j. See the calibration note.
    """
    p = sorted(marginals)
    if not p or any(not 0 <= v <= 1 for v in p) or not isinstance(threshold, int) or threshold < 0:
        raise ValueError("Invalid count experiment")
    if threshold == 0:
        return 1.0
    if threshold > len(p):
        return 0.0
    best = 1.0
    total = 0.0
    for i, v in enumerate(p, 1):
        total += v
        need = threshold - (len(p) - i)
        if need > 0:
            best = min(best, total / need)
    return best


def block_zero(blocks, minimum):
    """Independent clusters, sharp bound on seeing no triples."""
    d = defaultdict(float)
    for group, v in zip(blocks, minimum, strict=True):
        if not isfinite(v) or not 0 <= v <= 1:
            raise ValueError("Invalid event")
        if v:
            d[group] = max(d[group], v)
    return [len(d), float(f"{prod(1 - v for v in sorted(d.values())):.10g}")]


def analyze(rows, p):
    """All event definitions and groupings use request fields or forecasts."""
    import numpy as np

    if p.shape != (len(rows), 3) or not len(rows) or not np.all((p >= 0) & (p <= 1)):
        raise ValueError("Bad marginals")
    lo = np.clip(p.sum(axis=1) - 2, 0, 1).tolist()
    hi = p.min(axis=1).tolist()
    private = p.prod(axis=1).tolist()
    blocks = {
        "buyer": [v.buyer for v in rows],
        "heading": [v.code[:4] for v in rows],
        "product": [v.code for v in rows],
        "day": [v.day for v in rows],
        "buyer_product_day": [(v.buyer, v.code, v.day) for v in rows],
        "request": range(len(rows)),
    }

    def tails(m):
        return [round(upper_tail((1 - x for x in m), len(m) - j), 10) for j in (0, 1, 5, 10)]

    return {
        "expected_range": [round(fsum(x), 8) for x in (lo, hi)],
        "lower_above_half": sum(x > 0.5 for x in lo),
        "at_most_0_1_5_10": tails(lo),
        "private_at_most_0_1_5_10": tails(private),
        "zero_independent_blocks": {k: block_zero(b, lo) for k, b in blocks.items()},
        "zero_independent_sellers_per_row": {k: block_zero(b, private) for k, b in blocks.items()},
        "at_least_26": round(upper_tail(hi, 26), 10),
        "private_at_least_26": round(upper_tail(private, 26), 10),
    }


def panel(rows, y, forecasts, main, baseline):
    import numpy as np

    totals = y.sum(axis=1) == 3
    primary = forecasts[main]
    forced = primary.sum(axis=1) > 2
    buyer = [v.buyer for v in rows]
    if np.any(forced):
        highlighted = buyer[int(primary.sum(axis=1).argmax())]
        keep = np.asarray([v != highlighted for v in buyer])
        after = primary[keep].sum(axis=1)
        omit = {
            "remaining": int(keep.sum()),
            "triples": int(totals[keep].sum()),
            "lower": round(float(np.maximum(after - 2, 0).sum()), 8),
            "zero_upper": round(float(np.minimum(1, 3 - after.max())), 10),
        }
    else:
        omit = None
    return {
        "n": len(rows),
        "triples": int(totals.sum()),
        "main": main,
        "on_forced": int((totals & forced).sum()),
        "forced": int(forced.sum()),
        "forced_china": sum(v.china for v, t in zip(rows, forced, strict=True) if t),
        "triple_buyers": len({v for v, t in zip(buyer, totals, strict=True) if t}),
        "without_peak_buyer": omit,
        "models": {k: analyze(rows, forecasts[k]) for k in (main, baseline, "frequency")},
    }
