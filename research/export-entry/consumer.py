"""Freeze primary and alternate third links, then evaluate on a different basket."""

import argparse
import hashlib
import json
import random
from collections import defaultdict
from statistics import quantiles

import duckdb
from atlas_data import HERE, attach
from routes import INPUT

HEADINGS = ("4202", "6109", "6110", "6203", "6204", "6403", "6404", "6911", "9403")


def extract(db):
    db.execute(
        """
        CREATE TEMP TABLE supply AS
        SELECT year AS yr,country_id AS buyer,partner_country_id AS seller,
               product_hs92_code AS item,sum(import_value)::BIGINT AS usd
        FROM (FROM base.trade_2010_2019 UNION ALL BY NAME FROM base.trade_2020_2024)
        WHERE year BETWEEN 2013 AND 2023 AND import_value>0 AND country_id<>partner_country_id
          AND left(product_hs92_code,4) IN (SELECT unnest(?))
        GROUP BY ALL""",
        [list(HEADINGS)],
    )


def freeze(db):
    db.execute("""
        CREATE TEMP TABLE markets AS
        WITH totals AS (
            SELECT yr,buyer,item,sum(usd) AS amount,max(usd) AS largest,
                list(seller ORDER BY usd DESC,seller)[:4] AS sellers
            FROM supply WHERE yr BETWEEN 2015 AND 2023
            GROUP BY ALL HAVING sum(usd)>=10000000 AND 10*max(usd)>=3*sum(usd)
        ), history AS (
            SELECT m.yr,m.buyer,m.item,f.seller,sum(f.usd) AS sales,
                   max(f.yr)=m.yr AS active
            FROM totals m JOIN supply f ON m.buyer=f.buyer AND m.item=f.item
              AND f.yr BETWEEN m.yr-2 AND m.yr AND NOT list_contains(m.sellers[:3],f.seller)
            GROUP BY m.yr,m.buyer,m.item,f.seller
            QUALIFY row_number() OVER
                (PARTITION BY m.yr,m.buyer,m.item ORDER BY sum(f.usd) DESC, f.seller)=1
        )
        SELECT yr,buyer,item,amount,largest,sellers[1] AS leader,sellers[4] AS direct,
               h.seller AS past,coalesce(NOT h.active,false) AS dormant
        FROM totals LEFT JOIN history h USING(yr,buyer,item)
    """)
    digest = hashlib.sha256()
    n = 0
    for row in db.execute("FROM markets ORDER BY yr,buyer,item").fetchall():
        digest.update((json.dumps(row) + "\n").encode())
        n += 1
    if not n:
        raise ValueError("No eligible markets")
    return dict(
        release=INPUT,
        headings=list(HEADINGS),
        markets=n,
        lists=digest.hexdigest(),
        protocol=hashlib.sha256((HERE / "consumer.md").read_bytes()).hexdigest(),
    )


def events(db):
    db.execute("""
        CREATE TEMP TABLE outcomes AS
        WITH growth AS (
            SELECT m.*,f.seller,f.usd,
                if(f.seller<>m.leader,greatest(0,f.usd-coalesce(prev.usd,0)),0) AS gain
            FROM markets m LEFT JOIN supply f ON f.yr=m.yr+1 AND f.buyer=m.buyer AND f.item=m.item
            LEFT JOIN supply prev ON prev.yr=m.yr AND prev.buyer=m.buyer AND prev.item=m.item
              AND prev.seller=f.seller
        )
        SELECT buyer,yr,item,amount,sum(usd) AS later,
            2*coalesce(max(usd) FILTER(seller=leader),0)<=largest AS fell,
            direct IS DISTINCT FROM past AS changed,dormant,sum(gain) AS gains,
            max(if(seller=direct,gain,0))/greatest(1,sum(gain)) AS a,
            max(if(seller=past,gain,0))/greatest(1,sum(gain)) AS b
        FROM growth GROUP BY buyer,yr,item,amount,largest,direct,past,dormant""")
    return db.execute("""
        SELECT buyer,yr,left(item,4),changed,dormant,a,b FROM outcomes
        WHERE later IS NOT NULL AND fell ORDER BY buyer,yr,item""").fetchall()


def aggregate(rows, draws=5000):
    def means(group):
        n = len(group)
        if not n:
            return [0, None, None, None]
        a = sum(r[-2] for r in group) / n
        b = sum(r[-1] for r in group) / n
        return [n, round(a, 7), round(b, 7), round(b - a, 7)]

    grouped = defaultdict(list)
    for row in rows:
        grouped[row[0]].append(row[-1] - row[-2])
    if len(grouped) < 2:
        raise ValueError("Need more than one buyer")
    blocks = [(len(grouped[k]), sum(grouped[k])) for k in sorted(grouped)]
    rng = random.Random(23042015)
    changes = []
    for _ in range(draws):
        sample = rng.choices(blocks, k=len(blocks))
        n, s = zip(*sample, strict=True)
        changes.append(sum(s) / sum(n))
    q = quantiles(changes, n=1000, method="inclusive")
    result = dict(
        all_events=means(rows),
        changed=means([r for r in rows if r[3]]),
        dormant=means([r for r in rows if r[4]]),
        buyers=len(blocks),
        draws=draws,
        paired_interval=[round(q[i], 7) for i in (24, 499, 974)],
    )
    for col, label in [(1, "year"), (2, "heading")]:
        groups = {r[col] for r in rows}
        if len(groups) != 9:
            raise ValueError("Incomplete coverage")
        diffs = [means([r for r in rows if r[col] != key])[-1] for key in groups]
        result[label] = [min(diffs), max(diffs)]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"memory_limit": "2GB", "threads": 2}) as db:
        attach(db, "atlas-bilateral-v1")
        extract(db)
        lock = freeze(db)
        if not args.score:
            print(json.dumps(lock, indent=2))
            return
        if lock != json.loads((HERE / "consumer-lock.json").read_bytes()):
            raise ValueError("Changed selections")
        db.execute(
            """
            INSERT INTO supply
            SELECT year,country_id,partner_country_id,product_hs92_code,sum(import_value)
            FROM base.trade_2020_2024 WHERE year=2024 AND country_id<>partner_country_id
              AND import_value>0 AND left(product_hs92_code,4) IN (SELECT unnest(?))
            GROUP BY ALL""",
            [list(HEADINGS)],
        )
        summary = aggregate(events(db))
        n, missing, recovered = db.execute("""
           SELECT count(*),countif(later IS NULL),countif(fell AND later>=amount) FROM outcomes
        """).fetchone()
        if n != lock["markets"]:
            raise ValueError("Lost markets")
        print(json.dumps(dict(summary, missing=missing, recovered=recovered), indent=2))


if __name__ == "__main__":
    main()
