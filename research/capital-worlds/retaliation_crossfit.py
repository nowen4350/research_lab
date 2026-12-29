"""An explanatory cross-fit within the known 2025 decisions. Never a dated prediction."""

import math

from retaliation_predict import logit
from retaliation_score import ranks


def regressors(r, strict):
    continuous = [
        math.log(r["usd"]),
        r["s"],
        r["t"],
        math.log1p(r["n"]),
        r["v"],
        r["p"],
        math.log1p(r["old"]),
        math.log1p(r["recent"]),
        r["i"],
        r["food_consumer"],
    ]
    indicators = (r["naics"][:3], r["naics"], r["use"])
    extra = [logit(r["loss"]), logit(r["coverage"])] if strict else [-0.16 * r["v"] * r["net"]]
    return continuous, indicators, extra


def matrix(rows, train, strict):
    import numpy as np

    values = [regressors(r, strict) for r in rows]
    numbers, cats, extra = zip(*values, strict=True)
    dummies = []
    for field in zip(*cats, strict=True):
        for code in sorted(set(np.asarray(field)[train])):
            dummies.append([float(i == code) for i in field])
    sector = np.asarray(dummies).T

    def scale(raw):
        raw = np.asarray(raw, dtype=float)
        sd = raw[train].std(axis=0)
        return np.divide(
            raw - raw[train].mean(axis=0), sd, out=np.zeros_like(raw), where=sd > 1e-10
        )

    base = scale(numbers)
    # The quadratic dictionary on six controls includes V squared and V*p.
    terms = scale(np.column_stack([base[:, j] * base[:, k] for j in range(6) for k in range(j, 6)]))
    baseline = np.column_stack([np.ones(len(rows)), base, sector])
    flex = np.column_stack([baseline, terms])
    z = scale(extra)
    return {
        "base": baseline,
        "added": np.column_stack([baseline, z]),
        "flex": flex,
        "added_flex": np.column_stack([flex, z]),
    }


def crossfit(rows, strict):
    import numpy as np
    from trade_signal_fit import ridge

    y = np.array([float(r["chosen"]) for r in rows])
    folds = np.array([int(r["chapter"]) % 5 for r in rows])
    z = {}
    checks = []
    for fold in range(5):
        mask = folds == fold
        checks.append([int(mask.sum()), int(y[mask].sum())])
        if not mask.any() or len(set(y[~mask])) != 2:
            raise ValueError("Unsupported fold")
        for name, x in matrix(rows, ~mask, strict).items():
            pred = z.setdefault(name, np.full(len(rows), np.nan))
            pred[mask] = x[mask] @ ridge(x[~mask], y[~mask])
    if not all(np.isfinite(v).all() for v in z.values()):
        raise ValueError("Missing predictions")
    computed = [
        {**r, "scores": {k: round(float(v[i]), 9) for k, v in z.items()}}
        for i, r in enumerate(rows)
    ]
    result, detail = ranks(computed, list(z))
    improvements = {}
    for a, b in (("base", "added"), ("flex", "added_flex")):
        diff = np.array(detail[b]) - np.array(detail[a])
        loo = (diff.sum() - diff) / (len(diff) - 1)
        improvements[a] = {
            "gain": round(float(diff.mean()), 7),
            "deletion": [round(float(f(loo)), 7) for f in (min, max)],
        }
    return {
        "folds": checks,
        "rank": result,
        "changes": improvements,
        "log_loss": {k: round(float(np.mean(np.logaddexp(0, v) - y * v)), 7) for k, v in z.items()},
    }
