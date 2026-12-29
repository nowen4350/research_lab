"""Verify all prediction digests before matching any labels. Print aggregate scores only."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from trade_signal_data import CN, JP, panel
from trade_signal_fit import BASE, SCALE, TASKS, YEARS, seal, train, verify


@dataclass(frozen=True)
class Scored:
    year: int
    hs: str
    y: bool
    p: dict


def locked(root):
    data = {j: panel(root, YEARS[-1], j)[1] for j in (CN, JP)}
    fits, sizes = train(data[CN])
    predictions = {}
    for t in YEARS:
        stamp, predictions[t] = seal(fits, sizes, data, t)
        verify(stamp)
    return data, predictions


def gather(data, predictions, buyer, task):
    rows = []
    for t in YEARS:
        end = data[buyer][t]
        for r, p in predictions[t][buyer][task]:
            label = r.label(task, end.get(r.hs))
            if label is not None:
                rows.append(Scored(t, r.hs, label, p))
    return rows


def rounded(x):
    return round(float(x), 7)


def pair_score(rows, model):
    """One pair per positive and negative. Sum twice concordances to count ties exactly."""
    pairs = twice = seen = 0
    groups = defaultdict(lambda: [0, 0])
    for r in rows:
        groups[r.p[model]][int(r.y)] += 1
    positives = sum(n for _, n in groups.values())
    for _, (no, yes) in sorted(groups.items()):
        twice += yes * (2 * seen + no)
        seen += no
    pairs = seen * positives
    return twice, pairs


def ranks(rows, models):
    groups = defaultdict(list)
    for r in rows:
        groups[r.hs[:2], r.year].append(r)
    valid = [rr for rr in groups.values() if len({r.y for r in rr}) == 2]
    if not valid:
        raise ValueError("No within-chapter contrasts")
    result = {}
    for model in models:
        scores = [pair_score(rr, model) for rr in valid]
        pairs = sum(n for _, n in scores)
        result[model] = [
            rounded(sum(twice for twice, _ in scores) / (2 * pairs)),
            rounded(np.mean([twice / (2 * n) for twice, n in scores])),
        ]
    return {"cells": len(valid), "pairs": pairs, "auc_pooled_equal_cell": result}


def brier(rows, models):
    if not rows or any(not 0 <= r.p[m] <= SCALE for r in rows for m in models):
        raise ValueError("Missing observations or invalid probability")
    return np.array([[(r.p[m] / SCALE - r.y) ** 2 for m in models] for r in rows])


def advantage(error, focus, baselines):
    return np.min(error[..., baselines], axis=-1) - error[..., focus]


def sensitivity(rows, errors, focus, baselines):
    """Reselect the best simple rule in each resample, preserving all years per chapter."""
    levels, index, n = np.unique([r.hs[:2] for r in rows], return_inverse=True, return_counts=True)
    if len(levels) < 2:
        raise ValueError("Only one chapter")
    sums = np.zeros((len(levels), errors.shape[1]))
    np.add.at(sums, index, errors)
    avg = errors.mean(axis=0)
    gain = advantage(avg, focus, baselines)
    equal = advantage(np.mean(sums / n[:, None], axis=0), focus, baselines)
    deleted = (sums.sum(axis=0) - sums) / (len(rows) - n)[:, None]
    loo = advantage(deleted, focus, baselines)
    rng = np.random.default_rng(301)
    draws = rng.integers(len(levels), size=(5000, len(levels)))
    boot = sums[draws].sum(axis=1) / n[draws].sum(axis=1)[:, None]
    bounds = np.quantile(advantage(boot, focus, baselines), [0.025, 0.975])
    return {
        "gain": rounded(gain),
        "resample": list(map(rounded, bounds)),
        "drop": [rounded(min(loo)), rounded(max(loo))],
        "equal": rounded(equal),
    }


def bins(rows, model):
    groups = defaultdict(list)
    for r in rows:
        groups[min(4, r.p[model] * 5 // SCALE)].append(r)
    return [
        [i, len(rr), sum(r.y for r in rr), rounded(np.mean([r.p[model] / SCALE for r in rr]))]
        for i, rr in sorted(groups.items())
    ]


def compare(rows, task):
    if not rows:
        raise ValueError("Nothing scored")
    models = list(rows[0].p)
    simple = list(BASE) + (["status"] if task == "later" else [])
    main = models.index("supply")
    baseline = [models.index(m) for m in simple]
    errors = brier(rows, models)
    strongest = min(baseline, key=lambda i: errors[:, i].mean())
    supply = sensitivity(rows, errors, main, baseline)
    local = sensitivity(rows, errors, models.index("local"), baseline[:4])
    by_year = {}
    for year in YEARS:
        yy = [r for r in rows if r.year == year]
        avg = brier(yy, models).mean(axis=0)
        by_year[str(year)] = {
            "n": len(yy),
            "positive": sum(r.y for r in yy),
            "gain": rounded(advantage(avg, main, baseline)),
            "brier": {k: rounded(avg[i]) for i, k in enumerate(models)},
        }
    wins = sum(a["gain"] > 0 for a in by_year.values())
    return {
        "n": len(rows),
        "positive": sum(r.y for r in rows),
        "chapters": len({r.hs[:2] for r in rows}),
        "best": models[strongest],
        "brier": {k: rounded(v) for k, v in zip(models, errors.mean(axis=0), strict=True)},
        "supply": supply,
        "local_vs_four": local,
        "years": by_year,
        "wins": wins,
        "ranks": ranks(rows, models),
        "bins": {k: bins(rows, k) for k in ("share", "local", "supply")},
    }


def evaluate(data, predictions):
    result = {
        str(j): {task: compare(gather(data, predictions, j, task), task) for task in TASKS}
        for j in (CN, JP)
    }
    s = result[str(CN)]["full"]
    result["primary_pass"] = (
        s["supply"]["gain"] >= 0.002 and s["supply"]["resample"][0] > 0 and s["wins"] >= 2
    )
    return result
