"""Paired forecast scoring. Positive differences favor the first forecast."""

import numpy as np
from scipy.special import xlogy
from scipy.stats import rankdata

FLOOR = 1e-12
REPS = 3999
SEED = 3012018


def loss(y, p):
    prob = np.clip(p, FLOOR, 1 - FLOOR)
    return -xlogy(y, prob) - xlogy(1 - y, 1 - prob)


def auc(y, p):
    yes = y == 1
    k = int(yes.sum())
    if k in (0, len(y)):
        return None
    return (rankdata(p)[yes].sum() - k * (k + 1) / 2) / (k * (len(y) - k))


def score(y, pred):
    y = np.asarray(y)
    if y.ndim != 1 or len(y) == 0 or not np.isin(y, [0, 1]).all() or not pred:
        raise ValueError("Missing outcome comparison")
    values = {}
    for name, p in pred.items():
        p = np.asarray(p)
        if p.shape != y.shape or not np.isfinite(p).all() or np.any(p < 0) or np.any(p > 1):
            raise ValueError(f"Bad probabilities for {name}")
        values[name] = [loss(y, p).mean(), np.mean((p - y) ** 2), p.mean(), auc(y, p)]
    return {"n": len(y), "yes": int(y.sum()), "values": values}


def aggregate(values, groups):
    if len(values) != len(groups) or not len(values):
        raise ValueError("Missing or misaligned groups")
    _, group = np.unique(groups, return_inverse=True)
    return np.bincount(group, weights=values), np.bincount(group)


def cluster(values, groups, *, resample=True):
    sums, counts = aggregate(values, groups)
    count = len(counts)
    result = {
        "groups": count,
        "mean": sums.sum() / counts.sum(),
        "equal": np.mean(sums / counts),
        "largest": int(counts.max()),
        "wins": int((sums > 0).sum()),
    }
    if count > 1:
        omitted = (sums.sum() - sums) / (counts.sum() - counts)
        result["delete"] = [omitted.min(), omitted.max()]
        largest = np.argmax(counts)
        result["without_largest"] = omitted[largest]
        if resample:
            rng = np.random.default_rng(SEED)
            draws = rng.integers(0, count, size=(REPS, count))
            bootstrap = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
            result["range95"] = np.quantile(bootstrap, [0.025, 0.975]).tolist()
    return result


def paired(y, predictions, first, second, groups):
    diff = loss(y, predictions[second]) - loss(y, predictions[first])
    result = {"models": [first, second], "gain": diff.mean()}
    for key, values in groups.items():
        result[key] = cluster(diff, values)
    return result


def reliability(y, p):
    """Report denominator, mean prediction and event rate in five fixed-width bins."""
    out = []
    which = np.minimum((5 * p).astype(int), 4)
    for j in range(5):
        choose = which == j
        if choose.any():
            out.append([j, int(choose.sum()), p[choose].mean(), y[choose].mean()])
    return out


def subset(y, pred, mask, keys):
    use = np.asarray(mask, dtype=bool)
    if not use.any():
        return {"n": 0}
    return score(y[use], {k: pred[k][use] for k in keys})


def strict_comparison(y, pred, game, control, mixture, groups):
    primary = paired(y, pred, game, control, groups)
    second = paired(y, pred, game, mixture, groups)
    useful = bool(
        primary["gain"] >= 0.01 and primary["hs4"]["delete"][0] > 0 and second["gain"] > 0
    )
    return {
        "primary": primary,
        "rival": second,
        "useful": useful,
        "calibration": {k: reliability(y, pred[k]) for k in (game, control, mixture)},
    }
