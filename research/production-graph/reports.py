"""Count reporting breadth without exporting awards, addresses, or a ranked directory."""

import argparse
import json
from pathlib import Path

import duckdb
import owner_periods
from parent_check import parent_check
from treasury_inputs import HERE, ingest, results, single, source_lock, verified_years
from vintages import compare

from data.collections import cache

MANIFEST = HERE / "years.json"


def load_filings(db, root, manifest, scratch):
    for i, (year, path, n) in enumerate(verified_years(root, manifest)):
        ingest(
            db,
            path,
            "filings",
            (HERE / "sub-fields.sql").read_text(),
            n,
            f"""prime_award_awarding_agency_code='097'
                 AND subaward_action_date_fiscal_year='{year}'
                 AND subaward_action_date::DATE BETWEEN
                       '{year - 1}-10-01' AND '{year}-09-30'""",
            append=i > 0,
            scratch=scratch,
        )


def load(db, root, manifest, scratch):
    load_filings(db, root, manifest, scratch)
    lock = source_lock("contracts")
    ingest(
        db,
        cache.verified_files(root / "source-cache", lock)["contracts"],
        "actions",
        (HERE / "prime-fields.sql").read_text(),
        lock["counts"]["contracts"],
        "awarding_agency_code='097' AND action_date_fiscal_year='2025'",
        scratch=scratch,
    )
    db.execute((HERE / "report-views.sql").read_text())


def contract_summary(db):
    return results(
        db,
        """
      WITH scope AS (
          SELECT *,'all' AS category FROM actions
          UNION ALL SELECT *,'59' FROM actions WHERE psc LIKE '59%'
          UNION ALL SELECT *,psc FROM actions WHERE psc IN ('5961','5962','5998')
      )
      SELECT category, count(*) AS actions,count(DISTINCT transaction_key) AS transaction_keys,
             count(DISTINCT award) AS awards,
             countif(country IN ('CN','CHN')) AS cn_recipients,
             countif(origin IS NULL) AS null_origin,
             countif(origin IN ('CN','CHN')) AS cn_origin,
             count(DISTINCT award) FILTER (origin IN ('CN','CHN')) AS cn_origin_awards,
             countif(origin IN ('CN','CHN') AND amount>0) AS positive,
             countif(origin IN ('CN','CHN') AND amount<0) AS negative,
             countif(origin IN ('CN','CHN') AND amount=0) AS zero,
             countif(origin IN ('CN','CHN') AND modification='0') AS mod_zero,
             countif(origin IN ('CN','CHN') AND modification<>'0') AS mod_other,
             countif(origin IN ('CN','CHN') AND modification IS NULL) AS mod_missing
      FROM scope GROUP BY 1 ORDER BY 1
    """,
    )


def yearly(db):
    return results(
        db,
        """
        SELECT fy,count(*) AS reports,count(DISTINCT report) AS report_ids,
               countif(seller IS NULL) AS missing_sellers,
               countif(buyer IS NULL) AS missing_buyers,
               countif(country IS NULL) AS null_country,
               countif(area='CN') AS cn,
               count(DISTINCT seller) FILTER (area='CN') AS cn_sellers,
               countif(area='CN' AND fund='097') AS cn_defense_funding,
               countif(area='CN' AND amount>0) AS cn_positive,
               countif(area='CN' AND amount=0) AS cn_zero,
               countif(area='CN' AND amount<0) AS cn_negative
        FROM subs GROUP BY 1 ORDER BY 1
    """,
    )


def spans(db):
    return results(
        db,
        """
        SELECT area, count(*) AS sellers,
          sum(reports) AS reports,
          countif(years>=2) AS multiple_years,
          countif(primes>=2) AS multiple_primes,
          countif(parents>=2) AS multiple_prime_parents,
          countif(years>=2 AND primes>=2) AS both,
          countif(years>=2 AND parents>=2) AS years_and_parents,
          countif(primes>=2 AND last_seen-first_seen<30) AS short_multi_prime
        FROM reach WHERE area IN ('CN','JP','KR','TW','HK','MO')
        GROUP BY 1 ORDER BY 1
    """,
    )


def case(db, name, area):
    # Name selects a record for review. IDs stay separate even with a shared label.
    return single(
        db,
        """
        SELECT count(*) AS reports,count(DISTINCT report) AS report_ids,
            min(fy) AS first_fy,max(fy) AS last_fy,count(DISTINCT fy) AS years,
            count(DISTINCT seller) AS sellers,count(DISTINCT duns) AS duns,
            count(DISTINCT buyer) AS primes,count(DISTINCT buyer_parent) AS parents,
            count(DISTINCT award) AS awards,count(DISTINCT subnumber) AS numbers,
            countif(fund='097') AS defense_funded,
            countif(fund_name ILIKE '%civil works%') AS civil_works,
            countif(amount<0) AS negative,countif(fy=2025 AND same_pair) AS matched_fy25
        FROM subs LEFT JOIN (
            SELECT DISTINCT award,buyer,true AS same_pair FROM matched WHERE same_pair
        ) USING (award,buyer)
        WHERE area=? AND candidate=firm_key(?)
    """,
        [area, name],
    )


def summary(db):
    groups = {
        "containers": "Qingdao Jinhuanghai Container Co Ltd",
        "wafer": "Jinan Jingzheng Electronics Co Ltd",
        "industrial": "Liaoning Fu-An Heavy Industry Co Ltd",
        "lithium": "China Energy Lithium Co Ltd",
        "optics": "Fuzhou WTS Photonics Technology Co Ltd",
    }
    return {
        "prime": contract_summary(db),
        "examples": results(db, (HERE / "examples.sql").read_text()),
        "years": yearly(db),
        "reach": spans(db),
        "cases": {k: case(db, v, "CN") for k, v in groups.items()},
        "wafer_reports": results(
            db,
            """
           SELECT fy, count(*) AS reports, min(month(reported)) AS first_month,
                  countif(amount>0) AS positive, sum((amount*100)::BIGINT) AS cents
           FROM subs WHERE area='CN' AND scope='wafers' AND candidate=firm_key(?)
           GROUP BY 1 ORDER BY 1
        """,
            [groups["wafer"]],
        ),
        "matched": single(
            db,
            """
           SELECT count(*) AS reports,countif(same_award) AS award_only,
                  countif(same_pair) AS pair,countif(area='CN') AS cn,
                  countif(area='CN' AND same_pair) AS cn_pair,
                  countif(area='CN' AND region(performance)='CN') AS cn_performance
           FROM matched
        """,
        ),
        "diagnostic": single(
            db,
            """
           SELECT count(*) AS cn,count(DISTINCT report) AS report_ids,
               count(DISTINCT seller) AS cn_sellers,
               count(DISTINCT (seller,buyer,award,subnumber)) FILTER (
                  seller IS NOT NULL AND buyer IS NOT NULL AND award IS NOT NULL
                  AND subnumber IS NOT NULL) AS numbered,
               countif(seller IS NULL) AS missing_id,
               countif(scope='chip terms') AS chip_terms,
               countif(region(performance)='US') AS us_performance,
               countif(region(performance)='CN') AS cn_performance,
               countif(seller IN (SELECT seller FROM subs WHERE area<>'CN')) AS also_elsewhere
           FROM subs WHERE area='CN'
        """,
        ),
    }


def run(root, manifest=None, scratch=None):
    if scratch is None and Path("/dev/shm").is_dir():
        scratch = Path("/dev/shm")
    with duckdb.connect(config={"threads": 3, "memory_limit": "8GiB", "temp_directory": ""}) as db:
        load(db, root, manifest or json.loads(MANIFEST.read_bytes()), scratch)
        return {
            **summary(db),
            "owner_windows": owner_periods.check(db),
            "parent_review": parent_check(db, root, scratch),
            "august": compare(db, root, scratch),
        }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--scratch", type=Path)
    args = ap.parse_args()
    print(json.dumps(run(args.root, scratch=args.scratch), indent=2, sort_keys=True))
