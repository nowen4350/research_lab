"""Score the committed state-specific distributions and their mixtures."""

from collections import defaultdict
from random import Random

import numpy as np
from tariff_game_fit import menu
from tariff_game_lock import SCHEMES, SEAL, check
from tariff_game_policy import policy
from tariff_rank import SCALE
from tariff_score import RESULTS as PREVIOUS

from data.evidence import read


def mixture(states, family, y, weight=0.5):
    """Marginal probabilities, joint log loss per product under a shared priority."""
    n = len(y)
    if states.shape[1] == 1:
        probs = states[:, 0]
        return probs, -np.log(probs[np.arange(n), y]).mean()
    groups, key = np.unique(family, return_inverse=True)
    high = np.broadcast_to(weight, len(groups))
    w = np.stack((1 - high, high), axis=1)
    joint = np.log(w)
    np.add.at(joint, key, np.log(states[np.arange(n), :, y]))
    return (states * w[key, :, None]).sum(axis=1), -np.logaddexp(*joint.T).sum() / n


def loss(probs, y):
    return -np.log(probs[np.arange(len(y)), y])


def metrics(probs, y):
    named = y != 0
    early = y == 1
    p = probs[:, 1:].sum(axis=1)
    timing = probs[named, 1:] / p[named, None]
    return {
        "loss": loss(probs, y).mean(),
        "brier": np.square(probs - np.eye(3)[y]).sum(axis=1).mean(),
        "named": -np.log(np.where(named, p, probs[:, 0])).mean(),
        "early": -np.log(np.where(early, probs[:, 1], probs[:, 0] + probs[:, 2])).mean(),
        "timing": loss(timing, y[named] - 1).mean(),
    }


def contrast(gain, chapters):
    """Equal product weights within each resampled or reduced data set."""
    h, key, count = np.unique(chapters, return_inverse=True, return_counts=True)
    totals = np.bincount(key, weights=gain)
    if len(h) < 2 or len(gain) != int(count.sum()):
        raise ValueError("Insufficient chapters")
    reduced = (gain.sum() - totals) / (len(gain) - count)
    rng = Random(301)
    draws = np.array([rng.choices(range(len(h)), k=len(h)) for _ in range(5000)])
    resampled = np.sort(totals[draws].sum(axis=1) / count[draws].sum(axis=1))
    return {
        "gain": gain.mean(),
        "omit_one": [reduced.min(), reduced.max()],
        "resampled": resampled[[124, 4874]].tolist(),
        "better_equal_worse": [int((np.sign(totals) == s).sum()) for s in (1, 0, -1)],
        "passes": bool(gain.mean() >= 0.01 and reduced.min() > 0),
    }


def comparisons(data, y, outcome):
    """Opposite choices, within chapter/history or heading/six counts."""
    groups = defaultdict(lambda: ([], []))
    for i, label in enumerate(y):
        if outcome == "timing" and not label:
            continue
        if outcome == "detailed":
            key = data.family[i], tuple(data.history[i])
        else:
            key = data.chapter[i], bool(data.history[i].any())
        positive = label == 1 if outcome in ("timing", "early") else label != 0
        groups[key][int(positive)].append(i)
    chosen, omitted = [], []
    for no, yes in groups.values():
        if no and yes:
            chosen.extend(np.repeat(yes, len(no)))
            omitted.extend(np.tile(no, len(yes)))
    if not chosen:
        raise ValueError("Empty comparison")
    return np.array(chosen), np.array(omitted)


def ranking(data, rows, probs, y, outcome):
    yes, no = comparisons(data, y, outcome)
    sectors, key, count = np.unique(data.chapter[yes], return_inverse=True, return_counts=True)
    scores = {"trade": np.array([r["trade"] for r in rows])}
    for name, p in probs.items():
        if outcome == "early":
            rank = p[:, 1]
        elif outcome == "timing":
            rank = p[:, 1] / p[:, 1:].sum(axis=1)
        else:
            rank = p[:, 1:].sum(axis=1)
        scores[name] = np.rint(SCALE * rank).astype(np.int64)
    result = {
        "chapters": len(sectors),
        "pairs": len(yes),
        "products": len(np.union1d(yes, no)),
        "families": len(np.unique(data.family[np.union1d(yes, no)])),
        "equal": {},
        "pooled": {},
    }
    for name, rank in scores.items():
        points = (np.sign(rank[yes] - rank[no]) + 1) * 0.5
        result["equal"][name] = (np.bincount(key, weights=points) / count).mean()
        result["pooled"][name] = points.mean()
    return result


def selection(data, states, y):
    """The analyst observes a noisy binary signal shared by a whole family."""
    groups, key = np.unique(data.family, return_inverse=True)
    signal = np.bincount(key, weights=data.pressure > 0) > 0
    result = {"families": len(groups), "positive": int(signal.sum())}
    for case, weight in (
        ("aligned", np.where(signal, 0.75, 0.25)),
        ("reversed", np.where(signal, 0.25, 0.75)),
    ):
        by_model = {}
        for name in ("family", "schedule", "game"):
            p, joint = mixture(states[name], data.family, y, weight)
            by_model[name] = {"loss": loss(p, y).mean(), "joint": joint}
        result[case] = by_model
    return result


def score_predictions(bundle):
    rows = bundle["rows"]
    data, y = menu(rows), np.array(bundle["labels"])
    previous = read(PREVIOUS)
    actual = np.bincount(y)
    reference = previous["coverage"]["sample"]
    if actual.tolist() != [
        len(y) - reference["named"],
        reference["early"],
        reference["deferred_only"],
    ]:
        raise ValueError("Different outcomes")
    result = {
        "outcomes": actual.tolist(),
        "chapters": len(np.unique(data.chapter)),
        "families": len(np.unique(data.family)),
        "outside_tonnes_missing": sum(r["change"][-2] for r in rows),
        "absent_2018": sum(r["change"][-1] for r in rows),
        "ranges": {
            k: np.quantile(a, [0, 0.25, 0.5, 0.75, 1]).tolist()
            for k, a in (
                ("prior", data.prior),
                ("vulnerability", data.vulnerability),
            )
        },
    }
    for scheme in SCHEMES:
        states = {k: np.asarray(x) for k, x in bundle["predictions"][scheme].items()}
        forecasts, models = {}, {}
        for name, s in states.items():
            p, joint = mixture(s, data.family, y)
            models[name] = {**metrics(p, y), "joint": joint}
            forecasts[name] = p
        scored = {"models": models}
        if scheme != "refit":
            gain = loss(forecasts["family"], y) - loss(forecasts["game"], y)
            scored["primary"] = contrast(gain, data.chapter)
        if scheme == "sector":
            scored["selection"] = selection(data, states, y)
            scored["folds"] = [
                {"n": int(mask.sum()), "gain": gain[mask].mean()}
                for fold in range(5)
                if (mask := data.chapter % 5 == fold).any()
            ]
            scored["probability_totals"] = {
                k: forecasts[k].sum(axis=0).tolist()
                for k in ("family", "game", "no_channel", "full")
            }
            scored["ranking"] = {}
            for outcome in ("named", "early", "timing", "detailed"):
                table = ranking(data, rows, forecasts, y, outcome)
                if outcome == "detailed":
                    swaps = previous["exploratory"]["annex_counts"]["exceptions"]["swaps"]
                    if table["pairs"] != swaps:
                        raise ValueError("Detailed match differs")
                else:
                    old = previous["matched"][outcome]
                    for k in ("pairs", "chapters", "products"):
                        if table[k] != old[k]:
                            raise ValueError("Match differs", outcome, k)
                    for k in ("equal", "pooled"):
                        if round(float(table[k]["trade"]), 8) != old[k]["trade"]:
                            raise ValueError("Original ranking differs", outcome, k)
                scored["ranking"][outcome] = table
        result[scheme] = scored
    return result


def score(bundle):
    check(bundle)
    return {
        "sha256": read(SEAL)["sha256"],
        "forecast": score_predictions(bundle),
        "policy": policy(bundle),
    }
