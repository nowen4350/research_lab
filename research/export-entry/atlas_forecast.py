"""Refit nested export models on complete country and sector histories."""

import argparse
import json
import random
import sys
import time
from pathlib import Path
from statistics import quantiles

import duckdb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
try:
    from data.collections import cache, release
finally:
    sys.path.pop(0)

INPUT = "9ff61c0987b1063221dfc078e8657d929b3e708ce848af511c5ac21ce12c0f98"
MODES = ("countries", "crossed")
MODELS = ("simple", "industry", "distance_only", "both")
YEARS = (1999, 2004, 2009, 2014, 2019)


def panel(db):
    lock = json.loads((ROOT / "data/collections/atlas-v1.json").read_bytes())
    if release.identity(lock) != INPUT:
        raise ValueError("Changed Atlas release")
    path = cache.database(ROOT / ".local/collections", lock)
    db.execute("ATTACH '" + str(path).replace("'", "''") + "' AS base (READ_ONLY)")
    db.execute("CREATE TEMP TABLE panel AS " + (HERE / "panel.sql").read_text())
    counts = db.execute("""
        SELECT cohort,count(*),count(crossed),countif(crossed),countif(substantial),
               countif(trend=2),countif(crossed IS NULL AND substantial IS NOT NULL),
               countif(crossed IS NOT NULL AND substantial IS NULL)
        FROM panel GROUP BY cohort ORDER BY cohort""").fetchall()
    if tuple(r[0] for r in counts) != YEARS or any(r[-1] or r[-2] for r in counts):
        raise ValueError("Check outcome coverage")
    return [list(row[:6]) for row in counts]


def prepare(db):
    db.execute("""
        CREATE TEMP TABLE cells AS
        SELECT dense_rank() OVER (ORDER BY country) AS ci,
               dense_rank() OVER (ORDER BY sector) AS si,
               cohort,medical,100*(position_band+1)+10*size_band+trend AS basis,proximity,
               count(*)::BIGINT AS n, countif(crossed)::BIGINT AS hits,
               countif(substantial)::BIGINT AS large_hits
        FROM panel WHERE crossed IS NOT NULL
        GROUP BY country,sector,cohort,medical,position_band,size_band,trend,proximity""")
    return db.execute("SELECT max(ci),max(si) FROM cells").fetchone()


def weights(n, rng=None):
    if rng is None:
        return [1] * n
    scores = [0] * n
    for _ in range(n):
        scores[rng.randrange(n)] += 1
    return scores


def forecasts(target):
    # The GROUP BY retains all test cells. Windows end before the current cohort.
    cells = {
        "all_rows": "",
        "b": "basis",
        "s": "basis,si",
        "d": "basis,proximity",
        "f": "basis,si,proximity",
    }
    features = []
    for key, columns in cells.items():
        partition = "PARTITION BY " + columns if columns else ""
        frame = f"({partition} ORDER BY cohort RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)"
        for col in ("n", target):
            features.append(f"coalesce(sum({col}) OVER {frame},0)::DOUBLE AS {key}_{col}")

    def rate(key, parent):
        return f"({key}_{target}+50*{parent})/({key}_n+50)"

    return f"""
        WITH history AS (
            SELECT *, {",".join(features)} FROM grouped
        ), first_level AS (
            SELECT *, {rate("b", f"all_rows_{target}/all_rows_n")} AS simple
            FROM history WHERE cohort>1999 AND all_rows_n>0
        ), second_level AS (
            SELECT *, {rate("s", "simple")} AS industry, {rate("d", "simple")} AS distance_only
            FROM first_level
        )
        SELECT *, {rate("f", "industry")} AS both_model FROM second_level
        """


def evaluate(db, countries, sectors, detailed=False):
    db.execute(
        """
        CREATE OR REPLACE TEMP TABLE grouped AS
        WITH weighted AS (SELECT *, ?[ci]::BIGINT * ?[si] AS w FROM cells)
        SELECT cohort,medical,basis,si,proximity,sum(n*w)::BIGINT AS n,
               sum(hits*w)::BIGINT AS hits, sum(large_hits*w)::BIGINT AS large_hits
        FROM weighted WHERE w>0 GROUP BY ALL""",
        [countries, sectors],
    )
    result = {}
    for target in ("hits", "large_hits"):
        loss = ", ".join(
            f"sum(n*{m}*{m} + {target}*(1-2*{m}))/sum(n)"
            for m in ("simple", "industry", "distance_only", "both_model")
        )
        groups = "GROUP BY GROUPING SETS ((), (cohort), (medical))" if detailed else ""
        labels = "cohort, medical," if detailed else "NULL, NULL,"
        rows = db.execute(
            f"SELECT {labels} sum(n),sum({target}),{loss} FROM ({forecasts(target)}) {groups}"
        ).fetchall()
        for year, medical, n, positives, *scores in rows:
            if medical is False:
                continue
            key = target + "/" + ("medical" if medical else str(year or "all"))
            if not n or not all(s is not None and 0 <= s <= 1 for s in scores):
                raise ValueError("No test rows or invalid Brier loss")
            result[key] = [n, positives, *[round(s, 10) for s in scores]]
    return dict(sorted(result.items()))


def sample(db, dimensions, rep):
    nc, ns = dimensions
    rng = random.Random(5041999 + rep)
    country = weights(nc, rng)
    estimates = {}
    for mode, sector in zip(MODES, (weights(ns), weights(ns, rng)), strict=True):
        for key, (_, _, simple, industry, distance, both) in evaluate(
            db, country, sector, detailed=mode == "countries"
        ).items():
            estimates[mode + "/" + key] = [round(industry - both, 9), round(simple - distance, 9)]
    return estimates


def summarize(rows):
    if len(rows) < 2:
        raise ValueError("Need at least two complete paired draws")

    def interval(values):
        q = quantiles(values, n=1000, method="inclusive")
        return [round(q[i], 10) for i in (24, 499, 974)]

    return {
        key: [interval(col) for col in zip(*(r[key] for r in rows), strict=True)] for key in rows[0]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--seconds", type=int, help="Stop after completing the current draw")
    args = parser.parse_args()
    stop = time.monotonic() + args.seconds if args.seconds else None
    if args.draws < 2:
        parser.error("Specify at least two draws")
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        counts = panel(db)
        nc, ns = prepare(db)
        results = evaluate(db, weights(nc), weights(ns), True)
        record = dict(
            release=INPUT, dimensions=[nc, ns], coverage=counts, models=MODELS, point=results
        )
        print(json.dumps(record), file=sys.stderr, flush=True)
        with args.log.open("x") as f:
            for i in range(args.draws):
                print(json.dumps(sample(db, (nc, ns), i)), file=f, flush=True)
                if stop is not None and i >= 1 and time.monotonic() >= stop:
                    break
    rows = [json.loads(line) for line in args.log.read_text().splitlines()]
    print(json.dumps(dict(record, draws=len(rows), intervals=summarize(rows)), indent=2))


if __name__ == "__main__":
    main()
