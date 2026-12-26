"""Frozen equal-pair forecasts for the single-offer check. No row-level outputs in Git."""

import hashlib
import json
from math import fsum, isfinite, log1p
from statistics import mean

RULES = {"count": 4, "history": 7, "purchasing": 13, "materials": 16}


def pair(r):
    return r["psc"], r["industry"]


def index(rows):
    table = {pair(r): r for r in rows}
    if not table or len(table) != len(rows):
        raise ValueError("Missing or duplicate comparison cells")
    return table


def vector(r):
    n = r["awards"]
    return [
        1.0,
        log1p(n),
        log1p(r["recipients"]),
        float(r["recipients"] <= 3),
        r["one_bid"] / max(1, r["known"]),
        float(r["known"] > 0),
        log1p(r["known"]),
        log1p(r["families"]),
        r["largest"] / n,
        r["attached"] / n,
        r["arrangements"] / n,
        r["small"] / n,
        r["no_parent"] / n,
        log1p(r["materials"]),
        float(r["mentioned"]),
        float(r["majority"]),
    ]


def dot(a, b):
    return fsum(x * y for x, y in zip(a, b, strict=True))


def fit(features, rates):
    # Solve (X'X+diag(0,1,...,1)) b=X'y. Every leading minor is positive.
    if not features or len(features) != len(rates):
        raise ValueError("Missing training outcomes")
    columns = list(zip(*features, strict=True))
    rows = [
        [dot(x, z) + float(i == j and i > 0) for j, z in enumerate(columns)] + [dot(x, rates)]
        for i, x in enumerate(columns)
    ]
    for i, row in enumerate(rows):
        pivot = row[i]
        if pivot <= 0 or not isfinite(pivot):
            raise ValueError("Bad ridge pivot")
        row[:] = [x / pivot for x in row]
        for j, other in enumerate(rows):
            if i != j:
                multiple = other[i]
                other[:] = [x - multiple * y for x, y in zip(other, row, strict=True)]
    return [row[-1] for row in rows]


def digest(obj):
    body = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(body.encode()).hexdigest()


def predict(prior, observed, current):
    data = index(observed)
    train = index(prior)
    test = index(current)
    keep = sorted(k for k in train.keys() & data.keys() if data[k]["n"] >= 5)
    X = [vector(train[k]) for k in keep]
    y = [data[k]["singles"] / data[k]["n"] for k in keep]
    models = {m: fit([v[:n] for v in X], y) for m, n in RULES.items()}
    predictions = []
    for k in sorted(test):
        row = test[k]
        v = vector(row)
        estimates = {
            m: round(min(1.0, max(0.0, dot(coef, v[: len(coef)]))), 10)
            for m, coef in models.items()
        }
        predictions.append(dict(psc=k[0], industry=k[1], **estimates))
    receipt = {
        "training_pairs": len(X),
        "training_solicitations": sum(data[k]["n"] for k in keep),
        "training_target": round(mean(y), 8),
        "features_sha256": digest([prior, current]),
        "models": {m: [round(x, 10) for x in coef] for m, coef in models.items()},
        "predictions": len(predictions),
        "predictions_sha256": digest(predictions),
    }
    return predictions, receipt


def chosen(rows, rule):
    return sorted(rows, key=lambda x: (-x[rule], *pair(x)))[: len(rows) // 5]


def outcome(r, single_if_missing=None):
    if single_if_missing is None:
        return r["singles"] / r["n"]
    return (r["singles"] + int(single_if_missing) * r["missing"]) / (r["n"] + r["missing"])


def average(rows, mode=None):
    return mean(outcome(r, mode) for r in rows)


def brier(rows, rule):
    return mean((1 - r[rule]) ** 2 * outcome(r) + r[rule] ** 2 * (1 - outcome(r)) for r in rows)


def raw_scores(eligible, rows, rule):
    queue = chosen(eligible, rule)
    reviewed = chosen(rows, rule)
    known = {pair(x): x for x in rows}
    seen = [known[pair(x)] for x in queue if pair(x) in known]
    low = fsum(outcome(r) for r in seen) / len(queue)
    high = low + 1 - len(seen) / len(queue)
    return {
        "brier": brier(rows, rule),
        "yield": average(reviewed),
        "all_missing_multiple": average(reviewed, False),
        "all_missing_single": average(reviewed, True),
        "early_queue": len(queue),
        "early_scorable": len(seen),
        "early_scorable_yield": average(seen) if seen else None,
        "early_bounds": [low, high],
        "reviewed": len(reviewed),
        "mean_forecast": mean(r[rule] for r in rows),
    }


def comparison(rows, a, b, threshold, scored):
    sectors = sorted({r["industry"] for r in rows})
    y = scored[a]["yield"] - scored[b]["yield"]
    error = scored[a]["brier"] - scored[b]["brier"]
    verdict = "pass" if y >= threshold and error < 0 else "fail"
    if len(sectors) < 20 or len(rows) < 100:
        verdict = "open"
    gaps = []
    for sector in sectors:
        subset = [r for r in rows if r["industry"] != sector]
        if len(subset) >= 5:
            gaps.append(average(chosen(subset, a)) - average(chosen(subset, b)))
    overlap = len({pair(x) for x in chosen(rows, a)} & {pair(x) for x in chosen(rows, b)})
    return {
        "yield_change": y,
        "brier_change": error,
        "goal": threshold,
        "omit_one_industry": [min(gaps), max(gaps)] if gaps else None,
        "overlap": overlap,
        "decision": verdict,
    }


def rounded(x):
    if isinstance(x, float):
        return round(x, 9)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rounded(v) for v in x]
    return x


def score(predictions, outcomes):
    known = index(outcomes)
    eligible = index(predictions)
    common = sorted(known.keys() & eligible.keys())
    rows = [eligible[k] | known[k] for k in common if known[k]["n"] >= 5]
    if len(rows) < 5:
        raise ValueError("No review budget")
    scored = {m: raw_scores(predictions, rows, m) for m in RULES}
    return rounded(
        {
            "matched": len(common),
            "scorable": len(rows),
            "sectors": len({x["industry"] for x in rows}),
            "target": average(rows),
            "known": sum(x["n"] for x in rows),
            "unknown": sum(x["missing"] for x in rows),
            "models": scored,
            "purchasing_vs_count": comparison(rows, "purchasing", "count", 0.05, scored),
            "materials_vs_purchasing": comparison(rows, "materials", "purchasing", 0.01, scored),
        }
    )
