"""An oracle check of which products fill the observed number of places."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from tariff_game import rounded
from tariff_game_allocation_predict import FITS, LOCK, predict, receipt, strata
from tariff_game_challenge_predict import primary
from tariff_game_fit import menu
from tariff_game_lock import check
from tariff_game_score import loss
from tariff_rank import SCALE

from data.evidence import read


def event(group, probabilities, listed):
    """Log loss of one whole subset. Pair scores use inclusion probabilities."""
    actual = listed[group.rows]
    (chosen,) = np.flatnonzero((group.alternatives == actual).all(axis=1))
    p = np.asarray(probabilities)
    inclusion = p @ group.alternatives
    ranks = np.rint(inclusion * SCALE).astype(np.int64)
    diff = ranks[actual, None] - ranks[None, ~actual]
    return -np.log(p[chosen]), float(((np.sign(diff) + 1) / 2).sum())


def range_without_chapter(values, weights, chapter):
    _, key = np.unique(chapter, return_inverse=True)
    left = weights.sum() - np.bincount(key, weights=weights)
    if not len(left) or left.min() <= 0:
        raise ValueError("Too few chapters")
    ratios = (values.sum() - np.bincount(key, weights=values)) / left
    return [ratios.min(), ratios.max()]


def compare(groups, data, results, ids):
    n = np.array([len(groups[i].rows) for i in ids])
    k = np.array([groups[i].total for i in ids])
    a = np.array([groups[i].rows[0] for i in ids])
    chapters = data.chapter[a]
    pairs = int((k * (n - k)).sum())
    models = {}
    for name in results["sector"]:
        record = {}
        for scheme in ("sector", "refit"):
            costs, wins = results[scheme][name][ids].T
            record[scheme] = costs.sum() / n.sum()
            record[scheme + "_rank"] = wins.sum() / pairs
            if scheme == "sector":
                gain = costs - results["sector"]["game"][ids, 0]
                record["omit_one"] = range_without_chapter(gain, n, chapters)
        models[name] = record
    winners = all(
        models["game"]["sector"] < models[name]["sector"] and models[name]["omit_one"][0] > 0
        for name in ("family", *FITS)
    )
    return {
        "n": int(n.sum()),
        "listed": int(k.sum()),
        "pairs": pairs,
        "strata": len(ids),
        "chapters": len(np.unique(chapters)),
        "families": len(np.unique(data.family[a])),
        "stable_advantage": bool(winners),
        "models": models,
    }


def descriptive(data, labels, states):
    """The exploratory differences that motivated conditioning on stratum totals."""
    listed = (labels != 0).astype(int)
    p = {
        name: np.array(states[name]).mean(axis=1)
        for name in ("family", "game", "schedule", "no_reward")
    }
    gain = loss(p["family"], labels) - loss(p["game"], labels)
    by_pressure = {}
    for u in np.unique(data.pressure):
        mask = data.pressure == u
        by_pressure[str(u)] = {
            "n": int(mask.sum()),
            "listed": int(listed[mask].sum()),
            "probability": {name: 1 - q[mask, 0].mean() for name, q in p.items()},
            "gain": gain[mask].mean(),
        }
    blocks = defaultdict(list)
    for i, family in enumerate(data.family):
        blocks[family, tuple(data.history[i])].append(i)
    matches = {}
    for u in (0.0, 0.5):
        pairs = [
            (i, j)
            for indices in blocks.values()
            for i in indices
            if data.pressure[i] == 1
            for j in indices
            if data.pressure[j] == u
        ]
        i, j = np.array(pairs).T
        gap = listed[i] - listed[j]
        matches[str(u)] = {
            "n": len(i),
            "products": len(np.unique(pairs)),
            "families": len(np.unique(data.family[i])),
            "chapters": len(np.unique(data.chapter[i])),
            "immediate_only": int((gap == 1).sum()),
            "other_only": int((gap == -1).sum()),
            "difference": gap.mean(),
            "omit_one": range_without_chapter(gap, np.ones(len(i)), data.chapter[i]),
            "predicted": {name: (q[j, 0] - q[i, 0]).mean() for name, q in p.items()},
        }
    return {"by_pressure": by_pressure, "matches": matches}


def allocate(main):
    check(main)
    output = predict(main)
    seal = read(LOCK)
    if receipt(output) != seal:
        raise ValueError("Different allocation predictions")
    data = menu(main["rows"])
    labels = np.array(main["labels"])
    listed = labels != 0
    groups = strata(data, listed)
    results = {
        scheme: {
            name: np.array([event(g, p, listed) for g, p in zip(groups, model, strict=True)])
            for name, model in output[scheme].items()
        }
        for scheme in ("sector", "refit")
    }
    varied = np.array([np.ptp(data.pressure[g.rows]) > 0 for g in groups])
    result = {
        "hashes": seal["hashes"],
        "exploration": descriptive(data, labels, main["predictions"]["sector"]),
    }
    for name, ids in (
        ("all", np.arange(len(groups))),
        ("varied", np.flatnonzero(varied)),
        ("constant", np.flatnonzero(~varied)),
    ):
        result[name] = compare(groups, data, results, ids)
    return rounded(result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--root", type=Path)
    source.add_argument("--saved", type=Path)
    args = cli.parse_args()
    print(json.dumps(allocate(primary(args.root, args.saved)), indent=2, allow_nan=False))
