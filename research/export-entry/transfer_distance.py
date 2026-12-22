"""Remove each country's prior outcomes and compare two uses of product distance."""

import json
import random
from collections import defaultdict

import duckdb
from atlas_forecast import YEARS, evaluate, panel, prepare, summarize, weights


def levels(basis, sector, band):
    return ((), (basis,), (basis, sector), (basis, None, band), (basis, sector, band))


def predict(global_counts, own, keys, target):
    def stats(key):
        n, h = global_counts.get(key, (0, 0, 0))[0], global_counts.get(key, (0, 0, 0))[target]
        m, k = own.get(key, (0, 0, 0))[0], own.get(key, (0, 0, 0))[target]
        return n - m, h - k

    def rate(key, parent):
        n, h = stats(key)
        return (h + 50 * parent) / (n + 50)

    pool, base, group, band, joint = keys
    n, h = stats(pool)
    if n <= 0:
        raise ValueError("No earlier history outside test country")
    simple = rate(base, h / n)
    industry = rate(group, simple)
    distance = rate(band, simple)
    split = rate(joint, industry)
    shared = max(0, min(1, industry + 0.5 * (distance - simple)))
    return simple, industry, distance, split, shared


def add(totals, values):
    for j, x in enumerate(values):
        totals[j] += x


def run(db, draws=5000):
    nc, ns = prepare(db)
    reference = evaluate(db, weights(nc), weights(ns), True)
    history = defaultdict(lambda: [0] * 3)
    own = defaultdict(lambda: defaultdict(lambda: [0] * 3))
    totals = defaultdict(lambda: [0] * 7)
    countries = defaultdict(lambda: defaultdict(lambda: [0] * 3))
    for year in YEARS:
        rows = db.execute(
            """SELECT ci,basis,si,proximity,medical,n,hits,large_hits FROM cells
                    WHERE cohort=? ORDER BY ALL""",
            [year],
        ).fetchall()
        if year != YEARS[0]:
            for c, b, s, d, medical, n, hits, large in rows:
                keys = levels(b, s, d)
                for method, exclude in (("pooled", {}), ("outside", own[c])):
                    for t, (name, y) in enumerate((("hits", hits), ("large_hits", large)), 1):
                        p = predict(history, exclude, keys, t)
                        losses = [n * x * x + y * (1 - 2 * x) for x in p]
                        for label in (str(year), "all", *(("medical",) if medical else ())):
                            key = f"{method}/{name}/{label}"
                            add(totals[key], [n, y, *losses])
                            if label in ("all", "medical"):
                                add(
                                    countries[key][c - 1],
                                    [n, losses[1] - losses[3], losses[1] - losses[4]],
                                )
        # Add labels only after scoring the entire cohort.
        for c, b, s, d, _, n, hits, large in rows:
            for key in levels(b, s, d):
                add(history[key], (n, hits, large))
                add(own[c][key], (n, hits, large))
    points = {}
    for key, (n, y, *ls) in sorted(totals.items()):
        scores = [round(x / n, 10) for x in ls]
        if key.startswith("pooled/") and [n, y, *scores[:4]] != reference[key[7:]]:
            raise ValueError(f"Failed reference check {key}")
        points[key] = [n, y, *scores]
    replicates = []
    for i in range(draws):
        w = weights(nc, random.Random(5041999 + i))
        sample = {}
        for key, cs in sorted(countries.items()):
            n = a = b = 0
            for c, (count, x, y) in cs.items():
                n += count * w[c]
                a += x * w[c]
                b += y * w[c]
            sample[key] = [round(a / n, 10), round(b / n, 10)]
        replicates.append(sample)
    return dict(
        draws=draws,
        models=["simple", "industry", "distance", "split", "shared"],
        point=points,
        intervals=summarize(replicates),
    )


if __name__ == "__main__":
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        panel(db)
        print(json.dumps(run(db), indent=2))
