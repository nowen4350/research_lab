"""Score the registered predictions. Never source a predictor from the scoring book."""

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from objection_archive import SELLERS, private
from objection_game import MODELS, data
from objection_history import NAMES, answer, dates
from objection_inputs import (
    HERE,
    mark_dates,
    old_book,
    portal_book,
    sha,
    write_json,
)
from objection_lock import LOCK, programs, read, require, verify

RESULT = HERE / "objection-scores.json"
REPS = 4000
TOL = 0.001


def loss(y, p):
    import numpy as np

    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -np.where(y, np.log(p), np.log1p(-p))


def r(x):
    return round(float(x), 9)


def evaluate(y, p):
    import numpy as np
    from scipy.stats import rankdata

    y, p = y.ravel(), p.ravel()
    if not len(y):
        raise ValueError("Empty score")
    n = int(y.sum())
    k = len(y) - n
    auc = None
    if n and k:
        auc = r((rankdata(p)[y == 1].sum() - n * (n + 1) / 2) / (n * k))
    return {
        "log": r(loss(y, p).mean()),
        "brier": r(np.square(p - y).mean()),
        "mean": r(p.mean()),
        "auc": auc,
    }


def blocks(change, groups, seed, reps=REPS):
    """Independent whole-cluster bootstrap, weighting requests equally in each draw."""
    import numpy as np

    if len(groups) != len(change) or not len(change):
        raise ValueError("Block mismatch")
    _, inv = np.unique(groups, return_inverse=True)
    n = int(inv.max()) + 1
    counts = np.bincount(inv)
    sums = np.bincount(inv, weights=change)
    out = {"clusters": n, "max_fraction": r(counts.max() / len(change))}
    if n == 1:
        return out
    rng = np.random.default_rng(seed)
    draws = []
    for i in range(0, reps, 100):
        idx = rng.integers(0, n, (min(100, reps - i), n))
        draws.extend(sums[idx].sum(axis=1) / counts[idx].sum(axis=1))
    omit = (sums.sum() - sums) / (len(change) - counts)
    out["range95"] = [r(x) for x in np.quantile(draws, [0.025, 0.975])]
    out["omit_range"] = [r(omit.min()), r(omit.max())]
    out["equal_cluster"] = r((sums / counts).mean())
    return out


def outcome(test, rows, name):
    import numpy as np

    if len(rows) != len(test.requests) or any(test.requests.get(r.doc) != r for r in rows):
        raise ValueError("Test menu drift")
    y = []
    for req in rows:
        marks = dates(req, test.claims.get(req.doc, ()), NAMES[name], name == "portal")
        y.append(answer(marks, date(2200, 1, 1)))
    return np.asarray(y, dtype=float)


def split_record(y, p, pars=MODELS):
    return {"n": int(y.size), "hits": int(y.sum()), "scores": {k: evaluate(y, p[k]) for k in pars}}


def slice_record(y, p, keep):
    sub = y[keep]
    if not sub.size:
        return {"n": 0}
    return {
        "n": int(sub.size),
        "hits": int(sub.sum()),
        "rich": r(loss(sub, p["rich"][keep]).mean()),
        "gain": r((loss(sub, p["rich"][keep]) - loss(sub, p["game"][keep])).mean()),
        "game_mean": r(p["game"][keep].mean()),
    }


def score(risk, forecasts, test, name):
    import numpy as np

    n = len(risk.labels)
    rows = risk.rows[n:]
    y = outcome(test, rows, name)
    fit = {k: p[:n] for k, p in forecasts.items()}
    p = {k: v[n:] for k, v in forecasts.items()}
    out = {
        "development": split_record(risk.labels, fit),
        "held": split_record(y, p),
        "held_sellers": {},
        "subsets": {},
        "contrasts": {},
    }
    buyer = [a.buyer for a in rows]
    h4 = [a.code[:4] for a in rows]
    month = [a.day.month for a in rows]
    groups = {"buyer": buyer, "heading": h4, "day": [a.day.toordinal() for a in rows]}
    active = risk.count[n:] > 0
    for label, keep in [
        ("any_china", [a.china for a in rows]),
        ("china_only", [a.sole_china for a in rows]),
        ("other", [not a.china for a in rows]),
        ("seen_code", active),
        ("new_code", ~active),
        ("seen_buyer", np.isin(buyer, [r.buyer for r in risk.rows[:n]])),
        ("new_buyer", ~np.isin(buyer, [r.buyer for r in risk.rows[:n]])),
        ("invalid_size", [not a.tonnes for a in rows]),
        ("at_least_100kt", [a.tonnes >= 100000 for a in rows]),
        *[(f"month_{k}", np.array(month) == k) for k in (1, 2, 3)],
    ]:
        out["subsets"][label] = slice_record(y, p, keep)
    d = loss(y, p["rich"]) - loss(y, p["game"])
    for j, s in enumerate(SELLERS):
        record = slice_record(y, p, (slice(None), j))
        record["omit_gain"] = r(np.delete(d, j, axis=1).mean())
        out["held_sellers"][s] = record
    for k in ("rich", "adaptive", "pivotal", "charge", "reverse", "maximum", "shares", "full"):
        diff = (loss(y, p[k]) - loss(y, p["game"])).mean(axis=1)
        out["contrasts"][k] = {
            "gain": r(diff.mean()),
            **{
                group: blocks(diff, ids, 86121 + i) for i, (group, ids) in enumerate(groups.items())
            },
        }
    c = out["contrasts"]
    out["passes"] = bool(
        c["rich"]["gain"] >= TOL
        and all(c[key]["gain"] > 0 for key in ("adaptive", "pivotal", "charge"))
        and all(c["rich"][key].get("omit_range", [-1])[0] > 0 for key in ("buyer", "heading"))
        and all(v["omit_gain"] > 0 for v in out["held_sellers"].values())
    )
    out["calibration"] = {}
    for model in ("rich", "game", "pivotal", "adaptive"):
        buckets = []
        for a, b in zip(
            (0, 0.001, 0.01, 0.05, 0.2, 0.5), (0.001, 0.01, 0.05, 0.2, 0.5, 1.1), strict=True
        ):
            mask = (p[model] >= a) & (p[model] < b)
            if mask.any():
                buckets.append([a, int(mask.sum()), int(y[mask].sum()), r(p[model][mask].sum())])
        out["calibration"][model] = buckets
    out["distinct_positive_requests"] = int((y.sum(axis=1) > 0).sum())
    return out


def coverage(book):
    c = Counter(book.audit)
    c["requests"] = len(book.requests)
    c["with_link"] = len(book.claims)
    for doc, marks in book.claims.items():
        req = book.requests[doc]
        sellers = set()
        for claim in marks:
            c["links"] += 1
            if claim.seller in sellers:
                c["same_seller_again"] += 1
            sellers.add(claim.seller)
            if claim.stamp:
                ds = [d for d in mark_dates(claim.stamp) if d >= req.day]
                c["ambiguous"] += len(ds) > 1
                c["minimum_lag_over_60"] += (min(ds) - req.day).days > 60
                c["max_past_year_end"] += max(ds) > date(req.day.year, 12, 31)
    return dict(c)


def run(root, work):
    """Fail closed on any mismatch before decoding held marks."""
    require(work)
    verify(root, work)
    locked = json.loads(LOCK.read_text())
    result = {"lock_sha256": sha(LOCK), "bootstrap_repetitions": REPS, "cutoff": TOL}
    for name, book in programs(work):
        risk = data(book, name)
        preds = read(work, name, risk, locked[name])
        if name == "portal":
            held = portal_book(work, reveal=True)
            result["portal_development"] = coverage(
                type(book)(
                    requests={k: v for k, v in book.requests.items() if v.day.year == 2019},
                    claims=book.claims,
                    audit=book.audit,
                )
            )
        else:
            held = old_book(work, reveal=True)
        result[name] = score(risk, preds, held, name)
        result[name]["audit"] = coverage(held)
        print(
            name,
            len(held.requests),
            result[name]["held"]["hits"],
            result[name]["contrasts"]["rich"]["gain"],
            flush=True,
        )
        del risk, held
    result["joint_pass"] = result["old"]["passes"] and result["portal"]["passes"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = private(args.work)
    out = run(args.root, work)
    write_json(work / RESULT.name, out)
    if RESULT.is_file() and json.loads(RESULT.read_text()) != out:
        raise ValueError("Mismatched scores")


if __name__ == "__main__":
    main()
