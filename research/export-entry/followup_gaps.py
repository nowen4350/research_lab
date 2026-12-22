"""Locate the unresolved slots and calculate what would reverse the comparison."""

import json
from collections import defaultdict

import duckdb
from persistence import followup
from threshold import HERE, reference


def reversal(weights, margin):
    if margin <= 0:
        raise ValueError("Need positive observed advantage")
    gain = 0
    for i, w in enumerate(sorted(weights, reverse=True), 1):
        if w <= 0:
            raise ValueError("Expected positive deficit weights")
        gain += w
        if gain > margin + 1e-9:
            return i
    return None


def run(db):
    lock, assignments = reference(db)
    if lock != json.loads((HERE / "threshold-lock.json").read_bytes()):
        raise ValueError("Wrong rankings")
    observed = json.loads((HERE / "persistence.json").read_bytes())["1000000"]["scores"]["all"]
    selected = [
        (y, c, r[0], w[0], w[2])
        for (y, c), items in assignments.items()
        for r, w in items
        if w[0] or w[2]
    ]
    db.execute("""CREATE TEMP TABLE shortlists(cohort INTEGER, country_id INTEGER,
            product_hs92_code VARCHAR,industry DOUBLE,direct DOUBLE)""")
    db.executemany("INSERT INTO shortlists VALUES (?,?,?,?,?)", selected)
    followup(db, 1_000_000)
    rows = db.execute("""
        WITH gaps AS (
            SELECT s.* FROM shortlists s LEFT JOIN outcomes o
                USING(cohort,country_id,product_hs92_code)
            WHERE o.sustained IS NULL
        ), periods AS (
            SELECT g.*,cohort+k AS year FROM gaps g CROSS JOIN (VALUES(3),(4),(5)) years(k)
        ), flags AS (
            SELECT p.*,
                c.year IS NULL AS no_country_year, a.year IS NULL AS no_product,
                a.year IS NOT NULL AND (a.export_rca IS NULL OR a.export_value IS NULL)
                  AS incomplete
            FROM periods p
            LEFT JOIN base.hs92_country_year c USING(country_id,year)
            LEFT JOIN base.hs92_country_product_year_4 a USING(country_id,year,product_hs92_code)
        )
        SELECT cohort,country_id,product_hs92_code,industry,direct,
            CASE WHEN bool_or(no_country_year) THEN 'no_country_year'
                 WHEN bool_or(no_product) THEN 'absent_detail'
                 WHEN bool_or(incomplete) THEN 'missing_field' ELSE 'unexpected' END AS reason
        FROM flags GROUP BY ALL ORDER BY ALL
    """).fetchall()
    counts = defaultdict(lambda: [0, 0, 0, 0, 0])
    losses = []
    for _, _, _, i, d, reason in rows:
        if reason == "unexpected":
            raise ValueError("Unexplained gap")
        for k in ("all", reason):
            rec = counts[k]
            rec[0] += 1
            rec[1] += i
            rec[2] += d
            rec[3] += max(i - d, 0)
            rec[4] += max(d - i, 0)
        if i > d:
            losses.append(i - d)
    for j, key in enumerate(("industry", "exact"), 1):
        if round(counts["all"][j], 5) != observed[key]["missing"]:
            raise ValueError("Unresolved count mismatch")
    margin = observed["exact"]["hits"] - observed["industry"]["hits"]
    detail = db.execute((HERE / "check_detail.sql").read_text()).fetchall()
    if sum(row[1] for row in detail) != 3 * len(selected):
        raise ValueError("Detail join changed the population")
    return dict(
        detail=detail,
        gaps={k: [round(x, 6) for x in v] for k, v in counts.items()},
        deficit_rows=len(losses),
        minimum_to_reverse=reversal(losses, margin),
        required_weight_share=round(margin / sum(losses), 6),
    )


if __name__ == "__main__":
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        print(json.dumps(run(db), indent=2))
