"""One-to-one comparisons constrained by pre-decision scale. No subsequent trade is read."""

import math
from collections import Counter
from statistics import fmean

from retaliation_score import group, rate


def distance(a, b, narrow=False):
    if a["chapter"] != b["chapter"] or a["kind"] != b["kind"]:
        return None
    x, y = a["usd"], b["usd"]
    older = (a["prior"] > 0) != (b["prior"] > 0)
    use = a["use"] != b["use"]
    heading = a["family"] != b["family"]
    if max(x, y) > (2 if narrow else 4) * min(x, y) or (narrow and (older or use or heading)):
        return None
    return math.log(x / y, 4) ** 2 + ((a["s"] - b["s"]) / 0.25) ** 2 + heading + use + 0.25 * older


def match(rows, narrow=False):
    """One dummy per target. A dropped pair costs more than any total finite distance."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching

    if len({r["hs"] for r in rows}) != len(rows):
        raise ValueError("Repeated code in menu")
    matched = []
    support = Counter()
    for subset in group(rows, lambda r: (r["kind"], r["chapter"])).values():
        a = sorted((r for r in subset if r["chosen"]), key=lambda r: r["hs"])
        b = sorted((r for r in subset if not r["chosen"]), key=lambda r: r["hs"])
        if not a or not b:
            continue
        cost = 25 * (len(a) + 1)
        x = np.full((len(a), len(b) + len(a)), float(cost))
        x[:, : len(b)] = np.inf
        for i, yes in enumerate(a):
            for j, no in enumerate(b):
                d = distance(yes, no, narrow)
                if d is not None:
                    if not 0 <= d <= 20:
                        raise ValueError("Unbounded pair cost")
                    x[i, j] = d
                    support["edges"] += 1
        edges = np.isfinite(x[:, : len(b)])
        support["possible"] += int(edges.any(axis=1).sum())
        cardinality = np.count_nonzero(maximum_bipartite_matching(csr_matrix(edges)) >= 0)
        ri, ci = linear_sum_assignment(x)
        pairs = [(a[i], b[j]) for i, j in zip(ri, ci, strict=True) if j < len(b)]
        if len(pairs) != cardinality:
            raise ValueError("Failed largest assignment")
        matched.extend(pairs)
    if len({r["hs"] for p in matched for r in p}) != 2 * len(matched):
        raise ValueError("Overlapping pairs")
    return matched, dict(support)


def majority(pairs, key):
    """Mechanical sensitivity to relabeling and an unequal latent chance of selection."""
    w = losses = t = 0
    by = Counter(a["chapter"] for a, _ in pairs)
    wins = Counter()
    for a, b in pairs:
        first, second = a["scores"][key], b["scores"][key]
        w += int(first > second)
        losses += int(first < second)
        t += int(first == second)
        wins[a["chapter"]] += int(first > second) - int(first < second)
    # Favouring the apparent winner with odds gamma gives expected share gamma/(1+gamma).
    odds = rate(max(w, losses), min(w, losses))
    return {
        "wins": w,
        "ties": t,
        "losses": losses,
        "concordance": rate(2 * w + t, 2 * len(pairs)),
        "odds": odds,
        "flips": (abs(w - losses) + 1) // 2,
        "without_largest": (
            rate(
                2 * w + t - by[max(by, key=by.get)] - wins[max(by, key=by.get)],
                2 * (len(pairs) - max(by.values())),
            )
            if by
            else None
        ),
    }


def evaluate_pairs(rows, strict, narrow):
    keys = ("bill", "seller", "outside", "vulnerable", "control", "linear", "game")
    if strict:
        keys += ("risk", "cover", "risk_only", "cover_only", "supply", "reverse")
    pairs, info = match(rows, narrow)
    return {
        **info,
        "pairs": len(pairs),
        "selected": sum(r["chosen"] for r in rows),
        "families": len({a["family"] for a, _ in pairs}),
        "chapters": len({a["chapter"] for a, _ in pairs}),
        "same_heading": sum(a["family"] == b["family"] for a, b in pairs),
        "buyer_share_gap": round(fmean(a["s"] - b["s"] for a, b in pairs), 7) if pairs else None,
        "scores": {k: majority(pairs, k) for k in keys},
    }
