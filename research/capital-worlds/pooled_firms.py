"""Freeze smoothing rules before evaluating the four revised BTOS waves."""

import json
import sys
from fractions import Fraction as Q
from pathlib import Path

from firm_plan import DATES, HERE, LATER, SIZES, catalog, digest, sectors, sha

LOCK = HERE / "pooling-lock.json"
PLAN = HERE / "pooling-plan.md"
CODE = HERE / "pooled_firms.py"
NAMES = ("current", "intention", "past", "flat", "temporal", "sector")


def shrink(mean, obs, se, std):
    if se < 0 or std <= 0:
        raise ValueError("Check dispersion")
    return Q(mean * se**2 + obs * std**2, se**2 + std**2)


def point(panel, industry, cur, future, se, std=400):
    history = [v for v in panel if v is not None]
    other = [v for v in industry if v is not None]
    if len(history) < 3 or len(other) < 3 or None in (cur, future, se):
        return None
    prior = Q(sum(history), len(history))
    peer = Q(sum(other), len(other))
    return (
        Q(cur),
        Q(future),
        prior,
        Q(sum(history) + future, len(history) + 1),
        shrink(prior, future, se, std),
        shrink(peer, future, se, std),
    )


def predict(t, errors, std=400):
    use = [s for s in sectors(t) if s != "31"]
    for n in range(len(DATES) - 13, len(DATES) + len(LATER) - 13):
        if DATES[n] not in range(202609, 202613):
            raise ValueError("Check issue dates")
        for i in use:
            for k in SIZES:
                window = t[i, k, 28][n - 5 : n]
                peers = [t[j, k, 28][n] for j in use if i != j]
                se = errors[i, k, 28][n]
                values = point(window, peers, t[i, k, 7][n], t[i, k, 28][n], se, std)
                if values is not None:
                    yield i, k, n, se, values


def freeze(root, cells=None, errors=None):
    f = root / "joint.xlsx"
    if cells is None:
        cells = catalog(f)
    if errors is None:
        errors = catalog(f, 1)
    rows = [[i, k, n, s, *map(str, v)] for i, k, n, s, v in predict(cells, errors)]
    return {
        "source": sha(f),
        "protocol": sha(PLAN),
        "program": sha(CODE),
        "methods": list(NAMES),
        "population": len(rows),
        "digest": digest(rows),
    }


if __name__ == "__main__":
    print(json.dumps(freeze(Path(sys.argv[1]) / "scale-firms/work"), indent=2))
