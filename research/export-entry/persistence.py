"""Regrade the frozen lists on three consecutive years of reported specialization."""

import json

import duckdb
from threshold import HERE, METHODS, reference, report, score


def followup(db, floor):
    if floor not in (1_000_000, 10_000_000):
        raise ValueError("Unspecified dollar floor")
    # A country-product has at most one row per follow-up year in this source.
    db.execute(
        """
        CREATE OR REPLACE TEMP TABLE outcomes AS
        WITH observations AS (
            SELECT cohort,country_id,product_hs92_code,year,
                   export_rca>=1 AND export_value>=? AS met
            FROM base.hs92_country_product_year_4
            JOIN (VALUES (2004),(2009),(2014),(2019)) years(cohort)
              ON year BETWEEN cohort+3 AND cohort+5
        )
        SELECT cohort,country_id,product_hs92_code,
               CASE WHEN bool_or(NOT met) THEN false WHEN count(met)=3 THEN true END AS sustained,
               bool_or(met) FILTER (WHERE year=cohort+5) AS endpoint,
               count(*)=count(DISTINCT year) AS valid
        FROM observations GROUP BY ALL
    """,
        [floor],
    )
    if db.execute("SELECT bool_and(valid) FROM outcomes").fetchone() != (True,):
        raise ValueError("Missing data or duplicate annual outcomes")


def relabel(items, labels, check):
    for (y, c), group in items.items():
        for j, (row, w) in enumerate(group):
            code = row[0]
            sustained, end = labels.get((y, c, code), (None, None))
            if check and int(bool(end)) != row[-1]:
                raise ValueError("Year-five endpoint changed")
            group[j] = (
                (
                    code,
                    None,
                    None,
                    1,
                    int(sustained is not None),
                    int(bool(sustained)),
                    int(bool(end)),
                ),
                w,
            )


def refresh_outcomes(db, items, floor):
    followup(db, floor)
    for y in (2004, 2009, 2014, 2019):
        labels = {
            (y, c, k): (v, e)
            for c, k, v, e in db.execute(
                "SELECT country_id,product_hs92_code,sustained,endpoint "
                "FROM outcomes WHERE cohort=?",
                [y],
            ).fetchall()
        }
        relabel({key: v for key, v in items.items() if key[0] == y}, labels, floor == 1_000_000)
        del labels


def run(db):
    lock, items = reference(db)
    if lock != json.loads((HERE / "threshold-lock.json").read_bytes()):
        raise ValueError("Ranking mismatch")
    old = score(items)
    if old != json.loads((HERE / "threshold.json").read_bytes()):
        raise ValueError("Base replay failed")
    result = {}
    for floor in (1_000_000, 10_000_000):
        refresh_outcomes(db, items, floor)
        outcome = report(items, METHODS)
        if floor == 1_000_000:
            for year, models in outcome["scores"].items():
                for name, row in models.items():
                    if row["large_hits"] != old["scores"][year][name]["large_hits"]:
                        raise ValueError("Year-five total changed")
        result[str(floor)] = outcome
    return result


if __name__ == "__main__":
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        print(json.dumps(run(db), indent=2))
