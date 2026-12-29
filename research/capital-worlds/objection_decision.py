"""Read only late disposition labels on the frozen 2021 opportunity set."""

from collections import Counter
from math import fsum

from objection_archive import private
from objection_inputs import HERE, clean, hts, portal_rows, sha, us_date, write_json
from objection_route import BENCH, LOCK, MAIN, RESOLVED, SIZE, START, STOP, read
from objection_score import blocks, evaluate, loss, r

RESULT = HERE / "objection-route-scores.json"


def statuses(root, held):
    late = {}
    for header, row in portal_rows(root):
        if not START <= us_date(row[header.index("received_date")]) < STOP:
            continue
        if hts(row[header.index("hts")]) not in SIZE:
            continue
        i = int(row[header.index("id")])
        if i in late:
            raise ValueError("Duplicate docket")
        late[i] = clean(row[header.index("11/09 status")])
    if set(late) != {a.doc for a in held} or len(late) != len(held):
        raise ValueError("Different cohorts")
    return [late[a.doc] for a in held]


def adversary(y, p, q, done):
    """Mean gain range if every nonbinary status became either resolution."""
    import numpy as np

    grid = [loss(k, p) - loss(k, q) for k in (np.zeros_like(y), np.ones_like(y))]
    d = loss(y, p) - loss(y, q)
    return [r(np.where(done, d, f(*grid)).mean()) for f in (np.minimum, np.maximum)]


def report(held, p, joint, status):
    import numpy as np

    if len(held) != len(status) or joint.shape != (len(held), 4):
        raise ValueError("Wrong predictions")
    done = np.array([s in RESOLVED for s in status])
    y = np.array([s == "DENIED" for s in status], dtype=float)
    large = np.array([SIZE[a.code] == "large" for a in held])
    use = large & done
    if not np.any(use):
        raise ValueError("No resolved large-diameter requests")
    active = [a for a, d in zip(held, use, strict=True) if d]
    w = np.array([a.tonnes for a in active])
    buyer = [a.buyer for a in active]
    family = [a.code[:6] for a in active]
    month = [a.day.month for a in active]
    day = [a.day.toordinal() for a in active]
    score = {k: evaluate(y[use], v[use]) for k, v in p.items()}
    out = {
        "lock_sha256": sha(LOCK),
        "status": dict(Counter(status)),
        "large_scores": score,
        "large_predicted": {
            "sole_us": r(joint[use, 2:].sum(axis=1).mean()),
            "sole_us_denial": r(joint[use, 3].mean()),
            "other_denial": r(joint[use, 1].mean()),
        },
        "comparisons": {},
        "subsets": {},
    }
    for k in BENCH:
        d = loss(y[use], p[k][use]) - loss(y[use], p[MAIN][use])
        z = {
            "gain": r(d.mean()),
            "weighted_by_mass": r(np.average(d, weights=w)) if w.sum() else None,
            "adverse_resolution": adversary(y[large], p[k][large], p[MAIN][large], done[large]),
        }
        if k in {"hierarchy", "q3"}:
            for j, (name, group) in enumerate(
                [("buyer", buyer), ("family", family), ("month", month), ("day", day)]
            ):
                z[name] = blocks(d, group, 2825 + j)
        out["comparisons"][k] = z
    for key, keep in [
        ("all", np.ones(len(y), dtype=bool)),
        ("large", large),
        ("small", [SIZE[a.code] == "small" for a in held]),
        ("straddle", [SIZE[a.code] == "straddle" for a in held]),
        ("large_china", large & [a.china for a in held]),
        ("large_sole_china", large & [a.sole_china for a in held]),
        ("large_other", large & [not a.china for a in held]),
        ("large_discovery", [a.code in {"7304390072", "7304390080"} for a in held]),
        (
            "large_outside_discovery",
            large & [a.code not in {"7304390072", "7304390080"} for a in held],
        ),
        *[
            (f"large_{k}", large & [a.code.startswith(k) for a in held])
            for k in sorted(set(family))
        ],
        *[(f"large_m{k}", large & [a.day.month == k for a in held]) for k in range(2, 7)],
    ]:
        idx = done & keep
        result = {
            "menu": int(np.sum(keep)),
            "resolved": int(idx.sum()),
            "denied": int(y[idx].sum()),
        }
        if idx.any():
            result["resolved_t"] = round(fsum(held[j].tonnes for j in np.flatnonzero(idx)), 3)
            result["denied_t"] = round(
                fsum(held[j].tonnes for j in np.flatnonzero(idx & (y == 1))), 3
            )
            result["models"] = {
                k: [r(p[k][idx].mean()), r(loss(y[idx], p[k][idx]).mean())]
                for k in (MAIN, "hierarchy", "q3", "unrestricted_size", "learned")
            }
        out["subsets"][key] = result
    v = out["comparisons"]
    out["passed"] = all(c["gain"] > 0 for c in v.values()) and all(
        v[name]["gain"] >= 0.01
        and all(v[name][g].get("omit_range", [0])[0] > 0 for g in ("buyer", "family", "month"))
        for name in ("hierarchy", "q3")
    )
    return out


def run(root, work):
    held, models, joint = read(root, work)
    value = report(held, models, joint, statuses(root, held))
    write_json(private(work / RESULT.name), value)
    return value
