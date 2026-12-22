"""Conditional evaluation of one extra slot. Output only aggregate information."""

import json

import duckdb
from atlas_data import HERE, attach
from routes import plan, project, score


def inspect(db):
    db.execute("CREATE TEMP TABLE scores AS " + (HERE / "lookback.sql").read_text())
    metrics = [
        "first_two",
        "direct",
        "past",
        "abroad",
        "related",
        "learned",
        "best",
        "extended",
        "any_max",
    ]
    result = {}
    for year in [None, *range(2015, 2024)]:
        vals = db.execute(
            "SELECT count(*),"
            + ",".join(f"round(avg({m}),8)" for m in metrics)
            + " FROM scores WHERE yr<>?",
            [year or 0],
        ).fetchone()
        if not vals[0]:
            raise ValueError("Missing outcomes")
        result[str(year or "all")] = dict(zip(["events", *metrics], vals, strict=True))
    n, bad = db.execute("""
        SELECT count(*),countif(best<learned OR best>extended OR extended>any_max
                OR first_two+any_max>1.000000001 OR any_max IS NULL)
        FROM scores""").fetchone()
    if bad or sum(n - d["events"] for d in result.values()) != n:
        raise ValueError("Invalid ceilings or cohorts")
    return result


def main():
    with duckdb.connect(config={"threads": 2, "memory_limit": "2GB"}) as db:
        attach(db, "atlas-bilateral-v1")
        project(db, 2024)
        db.execute("CREATE TEMP TABLE final AS FROM flows WHERE yr=2024")
        db.execute("DELETE FROM flows WHERE yr=2024")
        if plan(db) != json.loads((HERE / "route-lock.json").read_bytes()):
            raise ValueError("Unexpected starting population")
        db.execute("INSERT INTO flows FROM final")
        if score(db) != json.loads((HERE / "route-results.json").read_bytes()):
            raise ValueError("Changed event definition")
        db.execute("""
        INSERT INTO flows
        SELECT year,country_id,partner_country_id,product_hs92_code,sum(import_value)
        FROM base.trade_2000_2009 WHERE year IN (2008,2009) AND import_value>0
          AND country_id<>partner_country_id AND left(product_hs92_code,4) IN
          (SELECT DISTINCT left(item,4) FROM flows)
        GROUP BY ALL""")
        print(json.dumps(inspect(db), indent=2))


if __name__ == "__main__":
    main()
