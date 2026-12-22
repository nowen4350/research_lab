"""Seal three alternative research queues for each medical trade market."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
try:
    from data.collections import cache, release
finally:
    sys.path.pop(0)

INPUT = "f8542d3c07d9bdc00d09ebd4371024f1495d8bba88b737c170f3fa4ff08132af"


def attach(db):
    lock = json.loads((ROOT / "data/collections/atlas-bilateral-v1.json").read_bytes())
    if release.identity(lock) != INPUT:
        raise ValueError("Wrong bilateral inputs")
    path = cache.database(ROOT / ".local/collections", lock)
    db.execute("ATTACH '" + str(path).replace("'", "''") + "' AS base (READ_ONLY)")


def project(db, end):
    db.execute(
        """
      CREATE TEMP TABLE flows AS
      SELECT year AS yr,country_id AS buyer,partner_country_id AS seller,
             product_hs92_code AS item,sum(import_value)::BIGINT AS usd
      FROM (FROM base.trade_2010_2019 UNION ALL BY NAME FROM base.trade_2020_2024)
      WHERE year BETWEEN 2010 AND ? AND import_value>0 AND country_id<>partner_country_id
        AND left(product_hs92_code,4) IN ('3002','3004','3005','3006',
               '9018','9019','9021','9022','9402')
      GROUP BY ALL""",
        [end],
    )


def plan(db):
    db.execute("CREATE TEMP TABLE plans AS " + (HERE / "routes.sql").read_text())
    h = hashlib.sha256()
    n = 0
    for row in db.execute("FROM plans ORDER BY yr,buyer,item").fetchall():
        for partners in row[-3:]:
            if (
                len(partners) > 3
                or len(set(partners)) != len(partners)
                or {row[1], row[3]} & set(partners)
            ):
                raise ValueError("Invalid shortlist")
        h.update((json.dumps(row) + "\n").encode())
        n += 1
    if not n:
        raise ValueError("No markets")
    return {
        "input": INPUT,
        "markets": n,
        "lists": h.hexdigest(),
        **{
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("routes.md", "routes.sql")
        },
    }


def score(db):
    db.execute("CREATE TEMP TABLE changes AS " + (HERE / "route-score.sql").read_text())
    total, missing = db.execute("SELECT count(*),countif(later IS NULL) FROM changes").fetchone()
    db.execute("CREATE TEMP VIEW events AS FROM changes WHERE later IS NOT NULL AND dropped")
    metrics = [
        "count(*) AS events",
        "countif(gains=0) AS no_gains",
        "countif(later>=amount) AS recovered",
        "round(sum(established)/nullif(sum(gains),0),6) AS established_share",
        "round(avg(if(gains>0,established/gains,0)),6) AS established_mean",
    ]
    for policy in ("direct", "world", "adjacent"):
        metrics.extend(
            [
                f"round(avg(if(gains>0,{policy}_sum/gains,0)),6) AS {policy}_share",
                f"countif({policy}_max*4>=lost) AS {policy}_quarter",
            ]
        )

    def summary(condition):
        output = db.execute("SELECT " + ",".join(metrics) + " FROM events WHERE " + condition)
        return dict(zip([c[0] for c in output.description], output.fetchone(), strict=True))

    result = dict(
        markets=total,
        missing=missing,
        all_events=summary("true"),
        continuing=summary("remaining>0"),
    )
    for column, name in [("yr", "year"), ("left(item,4)", "heading")]:
        omissions = db.execute(f"""
            WITH grouped AS (
            SELECT {column} AS g,count(*) AS n,
                   sum(if(gains>0,(adjacent_sum-direct_sum)/gains,0)) AS coverage,
                   sum((adjacent_max*4>=lost)::INT-(direct_max*4>=lost)::INT) AS quarter
            FROM events GROUP BY 1)
            SELECT count(*),min(share),max(share),min(hit),max(hit) FROM (
                SELECT (sum(coverage) OVER ()-coverage)/(sum(n) OVER ()-n) AS share,
                       (sum(quarter) OVER ()-quarter)/(sum(n) OVER ()-n) AS hit FROM grouped)
            """).fetchone()
        if omissions[0] < 2:
            raise ValueError("Too few omission groups")
        result["omit_" + name] = [omissions[0], *[round(x, 7) for x in omissions[1:]]]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"memory_limit": "2GB", "threads": 2}) as db:
        attach(db)
        project(db, 2023)
        lock = plan(db)
        if not args.score:
            print(json.dumps(lock, indent=2))
            return
        if lock != json.loads((HERE / "route-lock.json").read_bytes()):
            raise ValueError("Changed lists")
        db.execute("DROP TABLE flows")
        project(db, 2024)
        print(json.dumps(score(db), indent=2))


if __name__ == "__main__":
    main()
