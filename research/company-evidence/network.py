"""Build a private in-memory graph and emit aggregate diagnostics only."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

from data.collections import cache

HERE = Path(__file__).parent


def build(db, root):
    for name, alias in [
        ("contracts", "procurement"),
        ("gleif", "registry"),
        ("filers", "sec"),
        ("subawards", "subs"),
    ]:
        lock = json.loads(Path(f"data/collections/{name}-v1.json").read_bytes())
        if name == "subawards":
            with ZipFile(cache.verified_files(root, lock)[name]) as archive:
                (member,) = [f for f in archive.namelist() if f.endswith(".csv")]
                with TemporaryDirectory(dir="/dev/shm") as folder:
                    path = Path(folder) / "sub.csv"
                    with archive.open(member) as stream, path.open("wb") as out:
                        shutil.copyfileobj(stream, out, 4 << 20)
                    db.execute(
                        """CREATE TEMP TABLE raw AS
                        SELECT prime_awardee_uei, subawardee_uei, prime_award_unique_key,
                        subawardee_country_code, subawardee_parent_uei,
                        subawardee_name, prime_awardee_name, prime_awardee_zip_code,
                        subawardee_zip_code, prime_awardee_address_line_1,
                        subawardee_address_line_1, prime_awardee_country_code
                        FROM read_csv(?,header=true,all_varchar=true,delim=',',quote='"',escape='"')
                        """,
                        [str(path)],
                    )
            if db.sql("select count(*) from raw").fetchall() != [(lock["counts"][name],)]:
                raise ValueError("Subaward count changed")
        else:
            path = str(cache.database(root, lock)).replace("'", "''")
            db.execute(f"ATTACH '{path}' AS {alias} (READ_ONLY)")
    db.execute((HERE / "network.sql").read_text())
    db.execute((HERE / "address.sql").read_text())


def report(db):
    def rows(query, params=None):
        cur = db.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]

    def scenario(rule):
        ids = [r["supplier"] for r in rows(f"SELECT supplier FROM country_flags WHERE {rule}")]
        (result,) = rows("SELECT * FROM impact(?::VARCHAR[])", [ids])
        return dict(rule=rule, removed_ids=len(ids), **result)

    return dict(
        addresses=rows("SELECT * FROM accuracy ORDER BY stratum,method"),
        edges=rows("SELECT kind,count(*) AS links FROM edges GROUP BY kind ORDER BY kind"),
        reports=rows("""SELECT count(*) AS total,
        countif(buyer IS NULL OR supplier IS NULL) AS excluded,
        countif(buyer=supplier) AS self_reports,countif(country IN ('CN','CHN')) AS cn
        FROM subs"""),
        names=rows("""WITH counts AS (SELECT name_key(label) AS k,count(DISTINCT id) AS ids
        FROM names WHERE length(name_key(label))>=6 GROUP BY k)
        SELECT count(*) AS keys,countif(ids>1) AS shared,max(ids) AS largest FROM counts"""),
        matching=rows("""WITH truth AS (SELECT cik,min(id) AS expected FROM sec_ids GROUP BY cik
          HAVING count(*)=1), scores AS (
          SELECT source,id,method,count(lei) AS n,min(lei) AS choice
          FROM (SELECT DISTINCT source,id FROM probes)
          CROSS JOIN (VALUES ('exact'),('normalized')) m(method)
          LEFT JOIN candidates USING(source,id,method) GROUP BY ALL)
          SELECT source,method,count(*) AS probes,countif(n=0) AS unmatched,
          countif(n>1) AS ambiguous,countif(n=1) AS unique_match,
          countif(n=1 AND expected=choice) FILTER (WHERE source='sec') AS agrees,
          countif(n=1 AND expected<>choice) FILTER (WHERE source='sec') AS differs
          FROM scores LEFT JOIN truth ON source='sec' AND cik=id
          GROUP BY ALL ORDER BY source,method"""),
        baseline=rows("""SELECT count(DISTINCT buyer) AS primes,
          count(DISTINCT supplier) AS suppliers, countif(buyer=supplier) AS self_pairs,
          (SELECT count(*) FROM sole_links) AS single_external,
          (SELECT count(DISTINCT supplier) FROM sole_links) AS isolating_suppliers FROM pairs"""),
        removal=[scenario(rule) for rule in ("any_cn", "all_cn")],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(
        config={"threads": 3, "memory_limit": "8GB", "max_temp_directory_size": "0B"}
    ) as db:
        build(db, args.root)
        result = report(db)
    if args.check and result != json.loads((HERE / "network.json").read_text()):
        raise SystemExit("Network aggregates changed")
    print(json.dumps(result, indent=2))
