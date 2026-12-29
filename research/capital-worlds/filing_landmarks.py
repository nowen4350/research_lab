"""Retrospective checks of new-name arrivals after a fixed observation window.

Use only visible histories at the specified cut. Only the 35-to-69-day
comparison fits entirely on postings predating the other list's window.
"""

from collections import Counter, defaultdict

import numpy as np
from filing_game import binary_fit
from filing_metrics import paired, score
from filing_posts import EARLY
from filing_predict import Scale, design
from scipy.special import expit


def before(row, end):
    if end == "final":
        return True
    if end == "close":
        return row.lag <= 0
    return row.age < end


def window(menu, arrivals, start, end):
    """History at start. A fresh name can have appeared on another code."""
    visible = defaultdict(set)
    across = Counter()
    posts = Counter()
    for row in arrivals:
        if before(row, start):
            code, name = row.post.code, row.post.name
            if name not in visible[code]:
                across[name] += 1
                visible[code].add(name)
            posts[code] += 1
    features = []
    for m in menu:
        v = visible[m.code]
        features.append(
            [
                len(v),
                posts[m.code] - len(v),
                sum(across[a] - 1 for a in v),
            ]
        )
    new = Counter()
    repeats = Counter()
    for row in arrivals:
        if not before(row, start) and before(row, end):
            if row.post.name in visible[row.post.code]:
                repeats[row.post.code] += 1
            elif row.initial:
                new[row.post.code] += 1
    return (
        np.array(features),
        np.array([new[m.code] for m in menu]),
        np.array([repeats[m.code] for m in menu]),
    )


def probability(law, positions, elapsed, fraction, counts):
    """The elapsed share enters twice, in silence and the remaining exposure."""
    if not (0 <= elapsed <= 1 and 0 <= fraction <= 1 - elapsed + 1e-12):
        raise ValueError("Inconsistent observation window")
    integrated = -np.expm1(-fraction * law.rate[positions])
    forecasts = {"prior": (law.weight[positions] * integrated).sum(axis=1)}
    for name, k in (("silence", np.zeros_like(counts)), ("posterior", counts)):
        weights = law.posterior(positions, np.full(len(counts), elapsed), k, arrival=False)
        forecasts[name] = (weights * integrated).sum(axis=1)
    return forecasts


def fit_rules(x, fields, y, split):
    scale = Scale.learn(np.log1p(fields[:split]))
    if not np.all(scale.sd > 1e-9):
        raise ValueError("Insufficient variation in observation window")
    extra = scale.apply(np.log1p(fields))
    results = {}
    for name, count in (("static", 0), ("names", 1), ("network", 3)):
        features = np.column_stack((x, extra[:, :count]))
        param, _ = binary_fit(features[:split], y)
        results[name] = expit(features[split:] @ param)
    return results


def compare(plan, train, test, start, end):
    x1, more1, _ = window(train.menu, train.rows, start, end)
    x2, more2, again = window(test.menu, test.rows, start, end)
    prior = x2[:, 0]
    split = plan.split
    y = (more2 > 0).astype(int)
    target = (more1 > 0).astype(int)
    menu = train.menu + test.menu
    fields = np.vstack((x1, x2))
    predictions = {"rate": np.full(len(y), target.mean())}
    for key in ("activity", "full"):
        rules = fit_rules(design(menu, split, key), fields, target, split)
        predictions.update({key + "_" + k: v for k, v in rules.items()})
    limit = EARLY if end == EARLY else "final"
    total = sum(before(r, limit) for r in train.first)
    duration = x1[:, 0].sum() / total
    fraction = more1.sum() / total
    positions = np.arange(split, len(menu))
    law = plan.states["opening" if end == EARLY else "game"]
    predictions.update(probability(law, positions, duration, fraction, prior))
    if end != EARLY:
        predictions["mixture"] = probability(
            plan.states["mixture"], positions, duration, fraction, prior
        )["posterior"]
    if end == EARLY:
        predictions["uniform"] = probability(law, positions, start / end, 1 - start / end, prior)[
            "posterior"
        ]
    groups = {"hs4": [m.code[:4] for m in test.menu]}
    comparisons = {}
    for first, second in (
        ("posterior", "prior"),
        ("posterior", "silence"),
        ("posterior", "activity_static"),
        ("activity_names", "activity_static"),
        ("activity_network", "activity_names"),
        ("full_network", "full_static"),
    ):
        comparisons[first + "-" + second] = paired(y, predictions, first, second, groups)
    out = {
        "training": {
            "first": total,
            "before": x1[:, 0].sum(),
            "more": more1.sum(),
            "active_before": (x1[:, 0] > 0).sum(),
            "new_arrival": target.sum(),
        },
        "visible": prior.sum(),
        "new_names": more2.sum(),
        "more_paperwork_same_name": (again > 0).sum(),
        "forecast": score(y, predictions),
        "differences": comparisons,
    }
    for key, mask in (("silent", prior == 0), ("active", prior > 0)):
        out[key] = score(y[mask], {k: v[mask] for k, v in predictions.items()})
    return out


def landmarks(plan, train, test):
    return {
        key: compare(plan, train, test, start, end)
        for key, start, end in (
            ("first_69", 35, EARLY),
            ("to_close", EARLY, "close"),
            ("backlog", "close", "final"),
        )
    }
