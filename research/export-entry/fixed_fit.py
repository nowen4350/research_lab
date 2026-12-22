"""Vary the scoring population while holding the forecasts fixed."""

import json
import random

import duckdb
from atlas_forecast import evaluate, forecasts, panel, prepare, summarize, weights

DRAWS = 5000


def losses(db):
    # 'grouped' is the full unweighted training set left by evaluate.
    return db.execute(f"""
        WITH probabilities AS ({forecasts("hits")})
        SELECT c.ci-1,c.si-1,c.medical,sum(c.n),
            sum((p.industry-p.both_model)*(c.n*(p.industry+p.both_model)-2*c.hits)),
            sum((p.simple-p.distance_only)*(c.n*(p.simple+p.distance_only)-2*c.hits))
        FROM cells c JOIN probabilities p USING (cohort,medical,basis,si,proximity)
        GROUP BY ALL ORDER BY ALL""").fetchall()


def draw(rows, countries, sectors):
    n = a = b = 0
    for c, s, _, size, adjusted, unadjusted in rows:
        scale = countries[c] * sectors[s]
        if scale:
            n += size * scale
            a += adjusted * scale
            b += unadjusted * scale
    return [round(a / n, 10), round(b / n, 10)]


def collapse(rows):
    bins = {}
    for c, _, _, n, a, b in rows:
        x = bins.setdefault(c, [c, 0, None, 0, 0, 0])
        x[3] += n
        x[4] += a
        x[5] += b
    return list(bins.values())


def run(db, draws):
    nc, ns = prepare(db)
    point = evaluate(db, weights(nc), weights(ns), True)
    rows = losses(db)
    all_rows = collapse(rows)
    subset = collapse([r for r in rows if r[2]])
    for name, group in [("all", all_rows), ("medical", subset)]:
        n, _, simple, industry, distance, both = point["hits/" + name]
        a, b = draw(group, weights(nc), [1])
        if (
            sum(r[3] for r in group) != n
            or max(abs(a - industry + both), abs(b - simple + distance)) > 2e-10
        ):
            raise ValueError("Per-country losses fail to reproduce original scores")
    samples = []
    for i in range(draws):
        rng = random.Random(5041999 + i)
        c = weights(nc, rng)
        s = weights(ns, rng)
        samples.append(
            dict(
                countries=draw(all_rows, c, [1]),
                medical=draw(subset, c, [1]),
                crossed=draw(rows, c, s),
            )
        )
    return dict(draws=draws, intervals=summarize(samples))


if __name__ == "__main__":
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        panel(db)
        print(json.dumps(run(db, DRAWS), indent=2))
