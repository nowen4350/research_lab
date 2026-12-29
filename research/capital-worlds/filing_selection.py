"""Post-score selection and allocation diagnostics for the reported availability answers."""

from collections import Counter, defaultdict

import numpy as np
from filing_diagnostics import hypergeom
from scipy.optimize import brentq
from scipy.special import logsumexp


def selection_bounds(seen, total):
    """Rows are alternative/no alternative, columns denied/granted.

    Exhaust all assignments of missing answers. Decisions are known even for
    these postings. Gamma bounds max/min linked fraction over the four cells.
    """
    observed = np.asarray(seen, dtype=int)
    missing = np.asarray(total, dtype=int) - observed.sum(axis=0)
    if observed.shape != (2, 2) or np.any(observed < 0) or np.any(missing < 0):
        raise ValueError("Impossible observed margin")
    if (observed == 0).any():
        return {"zero_cell": True}
    u, v = np.meshgrid(np.arange(missing[0] + 1), np.arange(missing[1] + 1), indexing="ij")
    # Missing denials u and grants v reporting no alternative.
    high0, high1 = observed[1, 0] + u, observed[1, 1] + v
    low0, low1 = total[0] - high0, total[1] - high1
    share = np.stack(
        [
            observed[0, 0] / low0,
            observed[0, 1] / low1,
            observed[1, 0] / high0,
            observed[1, 1] / high1,
        ]
    )
    gamma = share.max(axis=0) / share.min(axis=0)
    delta = high1 / (high1 + high0) - low1 / (low1 + low0)
    effect = observed[1, 1] / observed[1].sum() - observed[0, 1] / observed[0].sum()
    flip = delta * np.sign(effect) <= 0
    thresholds = {}
    for cap in (1.25, 1.5, 1.75, 2, 3):
        use = gamma <= cap
        thresholds[str(cap)] = [delta[use].min(), delta[use].max()] if use.any() else None
    return {
        "assignments": int(delta.size),
        "observed": effect,
        "arbitrary": [delta.min(), delta.max()],
        "minimum_ratio": gamma.min(),
        "minimum_to_reverse": gamma[flip].min() if flip.any() else None,
        "bounds": thresholds,
    }


def exact_odds(blocks):
    """Condition on group margins, then tilt the exact convolution by log odds.

    This is an exchangeability diagnostic. The common odds ratio and cross-block
    independence are maintained assumptions, including when inverting tails.
    """
    base = np.ones(1)
    observed = groups = used = 0
    for pairs in blocks:
        n = len(pairs)
        k = sum(x for x, _ in pairs)
        g = sum(y for _, y in pairs)
        if 0 < k < n and 0 < g < n:
            groups += 1
            used += n
            observed += sum(x * y for x, y in pairs)
            base = np.convolve(base, hypergeom(n, k, g))
    if not groups:
        return {"groups": 0, "n": 0}
    if abs(base.sum() - 1) > 1e-11:
        raise ValueError("Missing probability")
    j = np.flatnonzero(base)
    reference = np.log(base[j])

    def tilted(log_odds):
        weights = reference + j * log_odds
        return np.exp(weights - logsumexp(weights))

    def odds(equation):
        return np.exp(brentq(equation, -60, 60))

    estimate = (
        odds(lambda b: tilted(b) @ j - observed)
        if j[0] < observed < j[-1]
        else (0.0 if observed == j[0] else None)
    )
    lower = 0.0 if observed == j[0] else odds(lambda b: tilted(b)[j >= observed].sum() - 0.025)
    upper = None if observed == j[-1] else odds(lambda b: tilted(b)[j <= observed].sum() - 0.025)
    null = tilted(0.0)
    two_sided = min(1.0, 2 * min(null[j <= observed].sum(), null[j >= observed].sum()))
    return {
        "groups": groups,
        "n": used,
        "observed": observed,
        "expected": null @ j,
        "odds": estimate,
        "exact95": [lower, upper],
        "two_sided": two_sided,
    }


def tables(rows):
    cells = np.zeros((2, 2), dtype=int)
    for _, x, y in rows:
        cells[x, y] += 1
    return cells


def analyze_claims(selected, answers, records):
    by_doc = {r.doc: r.label for r in records}
    linked = []
    relaxed = []
    for row, a in zip(selected, answers, strict=True):
        if row.post.doc != a.doc:
            raise ValueError("Answer order")
        if a.status in {"linked", "code"}:
            entry = (row, a.outcome("neither"), by_doc[a.doc])
            relaxed.append(entry)
            if a.status == "linked":
                linked.append(entry)
    total = np.bincount([by_doc[r.post.doc] for r in selected], minlength=2)
    data = tables(linked)
    result = {
        "cells": data.tolist(),
        "total": total.tolist(),
        "bounds": selection_bounds(data, total),
        "relaxed": tables(relaxed).tolist(),
        "before_close": tables([r for r in linked if r[0].lag <= 0]).tolist(),
        "after_close": tables([r for r in linked if r[0].lag > 0]).tolist(),
    }
    for name, feature in (
        ("all", lambda r: 1),
        ("heading", lambda r: r.post.code[:4]),
        ("code", lambda r: r.post.code),
        ("name", lambda r: r.post.name),
    ):
        blocks = defaultdict(list)
        for r, x, y in linked:
            blocks[feature(r)].append((x, y))
        result[name] = exact_odds(blocks.values())
        result[name]["multiple"] = sum(len(pairs) > 1 for pairs in blocks.values())
        result[name]["mixed"] = sum(len({x for x, _ in pairs}) > 1 for pairs in blocks.values())
    causes = Counter()
    for row, ans in zip(selected, answers, strict=True):
        causes[(ans.status, by_doc[row.post.doc])] += 1
    result["access"] = {key: [causes[key, 0], causes[key, 1]] for key, _ in sorted(causes)}
    return result
