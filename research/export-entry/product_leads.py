"""Do slightly better export probabilities buy more hits on fixed-size shortlists?"""

import hashlib
import json
import random
from collections import defaultdict
from statistics import quantiles
from typing import NamedTuple

import duckdb
from atlas_forecast import HERE, YEARS, panel
from transfer_distance import add, levels, predict

LIMIT = 10
# Digests in these locks cover weights by position, without the policy names.
UNNAMED = {
    "leads-lock.json": ("industry", "split", "shared", "uniform"),
    "threshold-lock.json": ("industry", "band", "exact", "uniform"),
    "precision-lock.json": ("tiebreak", "band", "exact", "industry"),
}


class Leads(NamedTuple):
    """Inclusion weights for one group. JSON keeps them as a plain list."""

    industry: float
    split: float
    shared: float
    uniform: float


def bind(lock, name, policies):
    """Fix the names and order of an old lock's policies. Record them in any new lock."""
    if name not in UNNAMED:
        return {**lock, "policies": list(policies)}
    if policies != UNNAMED[name]:
        raise ValueError(f"Policy names or order differ from {name}")
    return lock


def confirm(lock, name):
    if lock != json.loads((HERE / name).read_bytes()):
        raise ValueError(f"Rankings differ from {name}")


def inclusion(scores, sizes, budget):
    if budget < 1 or any(n <= 0 for n in sizes) or len(sizes) != len(scores):
        raise ValueError("Need positive sizes for all groups and a positive budget")
    if sum(sizes) <= budget:
        return [1.0] * len(scores)
    totals = defaultdict(int)
    for x, n in zip(scores, sizes, strict=True):
        totals[x] += n
    rate = {}
    for x, n in sorted(totals.items(), reverse=True):
        rate[x] = min(budget, n) / n
        budget = max(0, budget - n)
    return [rate[x] for x in scores]


def rank(history, own, groups):
    # Geography, features and group sizes only. No information about label availability.
    sizes = []
    scores = []
    for b, s, d, n in groups:
        _, industry, _, split, shared = predict(history, own, levels(b, s, d), 1)
        scores.append(Leads(industry=industry, split=split, shared=shared, uniform=0))
        sizes.append(n)
    columns = (inclusion(col, sizes, LIMIT) for col in zip(*scores, strict=True))
    return [Leads(*weights) for weights in zip(*columns, strict=True)]


def freeze(db):
    panel(db)
    history = defaultdict(lambda: [0] * 3)
    own = defaultdict(lambda: defaultdict(lambda: [0] * 3))
    decisions = {}
    for year in YEARS:
        rows = db.execute(
            """SELECT country,basis,sector,proximity,count(*),count(crossed),
                    count(*) FILTER (WHERE crossed),count(*) FILTER (WHERE substantial)
                FROM panel WHERE cohort=? GROUP BY ALL ORDER BY ALL""",
            [year],
        ).fetchall()
        if year != YEARS[0]:
            data = defaultdict(list)
            for c, b, s, d, n, complete, y, z in rows:
                data[c].append((b, s, d, n, complete, y, z))
            for c, group in data.items():
                choices = rank(history, own[c], [row[:4] for row in group])
                decisions[year, c] = list(zip(group, choices, strict=True))
        for c, b, s, d, _, n, y, z in rows:
            for k in levels(b, s, d):
                add(history[k], (n, y, z))
                add(own[c][k], (n, y, z))
    check = hashlib.sha256()
    for key, items in sorted(decisions.items()):
        check.update(json.dumps([key, [(r[:4], w) for r, w in items]]).encode())
    lock = dict(
        protocol=hashlib.sha256((HERE / "leads-protocol.md").read_bytes()).hexdigest(),
        queues=len(decisions),
        decisions=check.hexdigest(),
    )
    return bind(lock, "leads-lock.json", Leads._fields), decisions


def metrics(items, baseline):
    result = {k: [0.0] * 7 for k in items[0][1]._fields}
    for (_, _, _, n, complete, y, z), weights in items:
        start = getattr(weights, baseline)
        for model, w in weights._asdict().items():
            delta = w - start
            unknown = n - complete
            add(
                result[model],
                (
                    n * w,
                    y * w,
                    z * w,
                    unknown * w,
                    n * max(0, delta),
                    unknown * min(0, delta),
                    unknown * max(0, delta),
                ),
            )
    if any(
        abs(values[0] - min(LIMIT, sum(row[3] for row, _ in items))) > 1e-7
        for values in result.values()
    ):
        raise ValueError("Budget changed")
    return result


def report(decisions, *, baseline, contrast):
    """Compare every policy with the baseline and resample the contrast by country."""
    totals = defaultdict(lambda: defaultdict(lambda: [0.0] * 7))
    country = defaultdict(lambda: [0.0] * 3)
    for (year, c), items in decisions.items():
        rows = metrics(items, baseline)
        for k, v in rows.items():
            for period in (str(year), "all"):
                add(totals[period][k], v)
        a, b = rows[baseline], rows[contrast]
        add(country[c], (a[0], b[1] - a[1], b[2] - a[2]))
    out = {}
    for period, models in totals.items():
        base = models[baseline][1]
        out[period] = {}
        for k, (slots, y, z, missing, moved, lo, hi) in models.items():
            out[period][k] = dict(
                slots=round(slots),
                hits=round(y, 5),
                large_hits=round(z, 5),
                missing=round(missing, 5),
                moved=round(moved, 5),
                per_100=[
                    round(100 * v / slots, 6)
                    for v in (y, z, y - base, y - base + lo, y - base + hi)
                ],
            )
    rng = random.Random(743922)
    rows = list(country.values())
    draws = []
    for _ in range(5000):
        n, x, y = map(sum, zip(*rng.choices(rows, k=len(rows)), strict=True))
        draws.append((100 * x / n, 100 * y / n))
    intervals = []
    for col in zip(*draws, strict=True):
        q = quantiles(col, n=1000, method="inclusive")
        intervals.append([round(q[i], 6) for i in (24, 499, 974)])
    return {"countries": len(rows), "scores": out, f"{contrast}_gain_intervals": intervals}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        lock, decisions = freeze(db)
    if args.freeze:
        print(json.dumps(lock, indent=2))
    else:
        confirm(lock, "leads-lock.json")
        print(json.dumps(report(decisions, baseline="industry", contrast="shared"), indent=2))
