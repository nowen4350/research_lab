"""Open both later outcomes only after checking the April prediction lock."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from objection_archive import SELLERS, private
from objection_extension import LOCK, MODELS, STOP, VINTAGE, read
from objection_inputs import (
    HERE,
    clean,
    mark_dates,
    parse_marks,
    portal_rows,
    request,
    seller_name,
    sha,
    us_date,
    write_json,
)
from objection_score import REPS, TOL, blocks, loss, r, split_record

RESULT = HERE / "objection-reversal-scores.json"
FOCUS = ("frequency", "calibrated", "pivotal", "ordinary", "reverse", "outside_reverse", "free")


@dataclass
class Observed:
    y: object
    exact_us: object
    audit: dict


def labels(raw):
    """No time cutoff for actual eventual objections. Diagnose late dates."""
    y = [0] * 3
    exact = 0
    d = us_date(raw["received_date"])
    count = Counter()
    for name, stamp in parse_marks(raw["objections"]):
        dates = [dt for dt in mark_dates(stamp) if dt >= d]
        count["triple"] += 1
        count["bad_date"] += not dates
        if dates:
            count["ambiguous"] += len(dates) > 1
            count["lag_min_over_60"] += (min(dates) - d).days > 60
            count["lag_max_over_60"] += (max(dates) - d).days > 60
        k = seller_name(name)
        if k in SELLERS:
            j = SELLERS.index(k)
            count["repeat"] += y[j]
            count["named"] += 1
            y[j] = 1
            if clean(name) == clean(SELLERS[1]):
                exact = 1
    return y, exact, count


def reveal(root, expected):
    import numpy as np

    result = {}
    for header, row in portal_rows(root):
        day = us_date(row[header.index("received_date")])
        if not VINTAGE <= day < STOP:
            continue
        raw = dict(zip(header, row, strict=True))
        req = request(raw, True)
        if req.doc in result:
            raise ValueError("Duplicate event")
        result[req.doc] = (req, labels(raw))
    if not expected or len(result) != len(expected):
        raise ValueError("Event menu incomplete")
    y, exact = [], []
    stats = Counter()
    for item in expected:
        req, (events, us, counts) = result[item.doc]
        if req != item:
            raise ValueError("Test covariates changed")
        y.append(events)
        exact.append(us)
        stats.update(counts)
    return Observed(np.asarray(y, dtype=float), np.asarray(exact, dtype=float), dict(stats))


def oracle(y, p):
    """One held intercept per seller. A calibration diagnostic, never a prediction."""
    import numpy as np
    from scipy.optimize import brentq
    from scipy.special import expit, logit

    if y.shape != p.shape or y.ndim != 2 or not y.size:
        raise ValueError("Need matched seller columns")
    q = np.empty_like(p, dtype=float)
    for j in range(p.shape[1]):
        target = y[:, j].sum()
        if target == 0 or target == len(y):
            q[:, j] = target / len(y)
        else:
            u = logit(np.clip(p[:, j], 1e-15, 1 - 1e-15))
            shift = brentq(lambda a, u=u, target=target: expit(u + a).sum() - target, -100, 100)
            q[:, j] = expit(u + shift)
    if np.max(abs(q.sum(axis=0) - y.sum(axis=0))) > 1e-6:
        raise ArithmeticError("Failed to match held seller totals")
    return q


def part(y, p, cut):
    if not y[cut].size:
        return {"n": 0}
    sub = y[cut]
    return {
        "n": int(sub.size),
        "events": int(sub.sum()),
        "loss": {k: r(loss(sub, p[k][cut]).mean()) for k in FOCUS},
        "expected": {k: r(p[k][cut].sum()) for k in FOCUS},
    }


def contrast(y, p, rows):
    import numpy as np

    scores = split_record(y, p, MODELS)
    scores["held_count_oracle"] = {k: r(loss(y, oracle(y, p[k])).mean()) for k in MODELS}
    gains = {}
    for key in ("frequency", "pivotal", "calibrated", "ordinary", "free", "reverse_alone"):
        delta = loss(y, p[key]) - loss(y, p["reverse"])
        d = delta.mean(axis=1)
        gains[key] = {
            "overall": r(d.mean()),
            "leave_seller": [r(np.delete(delta, j, axis=1).mean()) for j in range(3)],
            "buyer": blocks(d, [a.buyer for a in rows], 3241),
            "heading": blocks(d, [a.code[:4] for a in rows], 3242),
        }
    scores["reverse_gains"] = gains
    scores["passes"] = bool(
        all(gains[k]["overall"] >= TOL for k in ("pivotal", "frequency"))
        and all(gains[k]["overall"] > 0 for k in ("calibrated", "ordinary"))
        and min(gains["pivotal"]["leave_seller"]) > 0
        and all(gains["pivotal"][k].get("omit_range", [-1])[0] > 0 for k in ("buyer", "heading"))
    )
    return scores


def run(root, work):
    import numpy as np

    panel, p = read(root, work)
    out = {
        "lock_sha256": sha(LOCK),
        "repetitions": REPS,
        "cutoff": TOL,
        "sellers": list(SELLERS),
        "training": split_record(panel.y, {k: a[: len(panel.y)] for k, a in p.items()}, MODELS),
    }
    held = reveal(root, panel.rows[len(panel.y) :])
    marks = np.vstack([panel.y, held.y])
    out["audit"] = held.audit
    for name in ("Q2", "Q3"):
        sl = panel.cuts()[name]
        y, rows = marks[sl], panel.rows[sl]
        pred = {k: v[sl] for k, v in p.items()}
        result = contrast(y, pred, rows)
        result["seller"] = {k: part(y, pred, (slice(None), j)) for j, k in enumerate(SELLERS)}
        exact = np.concatenate((panel.y[:, 1], held.exact_us))[sl]
        result["exact_us_steel"] = part(exact, {k: v[:, 1] for k, v in pred.items()}, slice(None))
        result["any_china"] = part(y, pred, np.array([a.china for a in rows]))
        result["china_only"] = part(y, pred, np.array([a.sole_china for a in rows]))
        result["age_adjusted_log_charge"] = [
            [r(np.min(x)), r(np.mean(x)), r(np.max(x))] for x in panel.charges[sl, :, 0].T
        ]
        out[name] = result
        print(name, len(rows), result["hits"], result["reverse_gains"]["pivotal"]["overall"])
    out["joint_pass"] = all(out[q]["passes"] for q in ("Q2", "Q3"))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = private(args.work)
    result = run(args.root, work)
    write_json(work / RESULT.name, result)
    if RESULT.is_file() and result != json.loads(RESULT.read_text()):
        raise ValueError("Later scores changed")
