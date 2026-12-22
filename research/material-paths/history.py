"""Study the incremental evidence from older filing partitions in memory."""

import argparse
import json
from pathlib import Path

import duckdb
from capabilities import FOCUS
from history_files import files
from patent_topics import HERE, LOCK, RULES, key

from data.collections import cache


def project(db, paths, root):
    db.execute("""CREATE TEMP TABLE history(y INTEGER, id VARCHAR, filed VARCHAR,
                applicant VARCHAR,title VARCHAR,classified BOOLEAN)""")
    # Older shards have different unrelated nested fields. Project before combining.
    for path in paths:
        db.execute(
            """INSERT INTO history
          SELECT ?,applicationNumberText,m.filingDate,m.firstApplicantName,m.inventionTitle,
            coalesce(regexp_matches(upper(m.cpcClassificationBag[1]),'^[A-HY][0-9]{2}[A-Z]'),false)
          FROM (SELECT applicationNumberText, applicationMetaData AS m FROM read_parquet(?))""",
            [int(Path(path).name[:4]), path],
        )
    lock = json.loads(LOCK.read_bytes())
    source = str(cache.database(root, lock)).replace("'", "''")
    db.execute(f"ATTACH '{source}' AS current_year (READ_ONLY)")
    db.execute("""INSERT INTO history SELECT 2025,application_id,filed,applicant,title,
        coalesce(regexp_matches(upper(cpc[1]),'^[A-HY][0-9]{2}[A-Z]'),false)
        FROM current_year.patents""")
    if (
        db.execute("SELECT count(*) FROM history WHERE y=2025").fetchall()[0][0]
        != lock["counts"]["patents"]
    ):
        raise ValueError("Incomplete current year")


def summarize(db):
    def query(sql):
        cur = db.execute(sql)
        return [dict(zip([d[0] for d in cur.description], r, strict=True)) for r in cur.fetchall()]

    import pyarrow as pa

    db.execute("CREATE TEMP TABLE buckets(company VARCHAR,k VARCHAR PRIMARY KEY)")
    db.executemany(
        "INSERT INTO buckets VALUES (?,?)",
        sorted({(f, key(n)) for f, names in FOCUS.items() for n in names}),
    )
    names = [
        x[0]
        for x in db.sql(
            "SELECT DISTINCT applicant FROM history WHERE applicant IS NOT NULL"
        ).fetchall()
    ]
    db.from_arrow(pa.table({"applicant": names, "k": [key(n) for n in names]})).create("labels")
    db.execute("""CREATE TEMP VIEW portfolio AS SELECT y,id,company,title,classified
        FROM history JOIN labels USING(applicant) JOIN buckets USING(k)""")
    db.execute("CREATE TEMP TABLE rules(topic VARCHAR,pattern VARCHAR)")
    db.executemany("INSERT INTO rules VALUES (?,?)", list(RULES.items()))
    db.execute("""CREATE TEMP VIEW evidence AS SELECT DISTINCT company,y,id,topic
        FROM portfolio CROSS JOIN rules WHERE regexp_matches(title,pattern,'i')""")
    result = dict(
        years=query("""SELECT y,count(*) AS filings,count(DISTINCT id) AS ids,
          countif(left(filed,4) IS DISTINCT FROM cast(y AS VARCHAR)) AS date_discrepancies,
          countif(classified) AS classified,countif(k<>'') AS named,
          count(DISTINCT nullif(k,'')) AS names
          FROM history LEFT JOIN labels USING(applicant) GROUP BY y ORDER BY y"""),
        total=query("""SELECT count(*) AS filings,count(DISTINCT id) AS ids,
          count(DISTINCT nullif(k,'')) AS names FROM history LEFT JOIN labels USING(applicant)"""),
        pilot=query("""SELECT company,y,count(*) AS filings,countif(classified) AS classified
          FROM portfolio GROUP BY ALL ORDER BY company,y"""),
        comparison=query("""SELECT company,topic,
          count(DISTINCT id) FILTER (WHERE y<2025) AS earlier,
          count(DISTINCT id) FILTER (WHERE y=2025) AS latest, count(DISTINCT y) AS years
          FROM evidence GROUP BY ALL ORDER BY company,topic"""),
    )
    if result["total"][0]["filings"] != result["total"][0]["ids"]:
        raise ValueError("Missing or overlapping application IDs")
    return result


def run(root):
    with duckdb.connect(
        config={"threads": 3, "memory_limit": "7GB", "max_temp_directory_size": "0B"}
    ) as db:
        project(db, files(root / "patents-history"), root / "source-cache")
        return summarize(db)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = run(args.root)
    if args.check and result != json.loads((HERE / "history.json").read_text()):
        raise SystemExit("Historical counts changed")
    print(json.dumps(result, indent=2))
