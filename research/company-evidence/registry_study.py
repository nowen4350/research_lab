"""Offline comparison of registry coverage with prespecified city claims."""

import argparse
import json
from pathlib import Path

import duckdb

from data.collections import cache
from data.registries import municipal, north_america, sources

HERE = Path(__file__).parent


def build(db, root):
    lock = json.loads(Path("data/collections/gleif-v1.json").read_text())
    path = cache.database(root / "source-cache", lock)
    db.execute("ATTACH '" + str(path).replace("'", "''") + "' AS reg (READ_ONLY)")
    paths = sources.files(root / "registries")
    municipal.build(db, paths)
    north_america.reports(db, paths)
    north_america.frs(db, paths["frs-202612.zip"])
    db.execute((HERE / "registry_graph.sql").read_text())


def report(db):
    def rows(sql, params=None):
        cur = db.execute(sql, params)
        return [dict(zip([d[0] for d in cur.description], r, strict=True)) for r in cur.fetchall()]

    claims = json.loads((HERE / "city-claims.json").read_text())
    cities = sorted({c[k] for c in claims for k in ("origin", "destination") if k in c})
    return dict(
        us=rows("""SELECT count(*) AS facilities,count(DISTINCT registry_id) AS ids,
          (SELECT count(*) FROM industry) AS industry_rows,
          (SELECT count(DISTINCT registry_id) FROM epa_industries) AS coded_ids
          FROM facilities"""),
        us_reports=rows("""SELECT count(*) AS rows_total,count(DISTINCT facility_id) AS tri_ids,
          count(DISTINCT registry_id) AS reported_frs,
          count(DISTINCT company) AS parent_labels,
          (SELECT count(DISTINCT registry_id) FROM us_sites) AS linked_frs,
          (SELECT count(DISTINCT facility_id) FROM us_sites) AS linked_tri,
          (SELECT count(DISTINCT registry_id) FROM us_sites t
           SEMI JOIN epa_industries i ON t.registry_id=i.registry_id AND t.naics=i.naics_code
          ) AS same_industry FROM tri"""),
        canada=rows("""SELECT count(*) AS rows_total,count(DISTINCT facility_id) AS ids,
          count(DISTINCT company) AS company_labels FROM npri"""),
        pilot=rows("""SELECT count(DISTINCT registry_id) AS sites,
          count(DISTINCT (state_code,city_name)) AS cities,
          (SELECT count(DISTINCT facility_id) FROM ca_reports
           WHERE upper(company)='BOEING CANADA OPERATIONS LTD.') AS canada_ids
          FROM us_sites WHERE company='THE BOEING CO'"""),
        examples=rows(
            """WITH targets AS (SELECT unnest(?) AS location)
          SELECT location,count(DISTINCT s.registry_id) AS facilities FROM targets
          LEFT JOIN us_sites s ON upper(trim(s.state_code)||'/'||trim(s.city_name))=location
          AND s.company='THE BOEING CO' GROUP BY location ORDER BY location""",
            [cities],
        ),
        municipal=rows("""SELECT city,count(*) AS listings,count(DISTINCT label) AS labels,
          count(DISTINCT (district,label)) AS local_labels,
          count(DISTINCT registration) AS reported_codes,
          count(DISTINCT registration) FILTER (
            WHERE regexp_full_match(registration,'[0-9A-HJ-NPQRTUWXY]{18}')) AS eligible_codes
          FROM municipal GROUP BY city ORDER BY city"""),
        categories=rows("""SELECT city,category,count(*) AS listings FROM municipal
          GROUP BY ALL ORDER BY city,category"""),
        china=rows("""SELECT count(DISTINCT registration) AS matched,
          count(DISTINCT lei) AS leis,count(DISTINCT label) AS labels,
          count(DISTINCT registration) FILTER (WHERE label=legal_name) AS also_exact,
          (SELECT count(*) FROM (SELECT registration FROM by_code GROUP BY registration
           HAVING count(DISTINCT lei)>1)) AS ambiguous,
          (SELECT count(*) FROM (SELECT registration FROM listed WHERE registration IS NOT NULL
           GROUP BY registration HAVING count(DISTINCT label)>1)) AS multiple_labels
          FROM by_code"""),
        candidates=rows("""SELECT city,count(DISTINCT label) AS exact_names,
          count(DISTINCT lei) AS leis FROM by_name GROUP BY city ORDER BY city"""),
        edges=rows("""SELECT split_part(src,':',1) AS origin,kind,count(*) AS links
          FROM registry_edges GROUP BY ALL ORDER BY origin,kind"""),
    )


def run(root):
    with duckdb.connect(
        config={"threads": 3, "memory_limit": "7GB", "max_temp_directory_size": "0B"}
    ) as db:
        build(db, root)
        return report(db)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = run(args.root)
    if args.check and result != json.loads((HERE / "registry-results.json").read_text()):
        raise SystemExit("Registry counts changed")
    print(json.dumps(result, indent=2, ensure_ascii=False))
