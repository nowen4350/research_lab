"""Read two frozen Defense archives. Keep names and identifiers in the connection."""

import json
from datetime import date
from pathlib import Path

import duckdb
import hudson_test
from cooling_rules import HERE, MONTHS, OTHER, PSC, decision, lock, screen
from treasury_inputs import file_digest, ingest, results, single
from vintages import AUGUST

FIELDS = """
    country_of_product_or_service_origin_code AS origin,
    recipient_country_code AS country, recipient_parent_uei AS owner,
    funding_agency_code AS funding
"""


def populate(db, root, year):
    n, digest = AUGUST[year]
    archive = root / "industry/august" / f"FY{year}_097_Contracts_Full_20260806.zip"
    if file_digest(archive) != digest:
        raise ValueError(f"Changed FY{year} archive")
    ram = Path("/dev/shm")
    ingest(
        db,
        archive,
        "annual",
        (OTHER / "brand-fields.sql").read_text() + "," + FIELDS,
        n,
        f"awarding_agency_code='097' AND action_date_fiscal_year='{year}'",
        scratch=ram if ram.is_dir() else None,
    )
    return n


def scope(db, year):
    # A sentinel prevents a phrase from bridging two different name columns.
    db.execute("""
        CREATE TEMP VIEW named AS
        SELECT *, upper(concat_ws(' XBOUNDARYMARKERX ',recipient_name,recipient_name_raw,
                    recipient_parent_name,recipient_parent_name_raw)) AS labels
        FROM annual;
    """)
    db.execute(
        """
        CREATE TEMP TABLE positive AS
        SELECT nullif(trim(award), '') AS award, nullif(trim(action_id), '') AS action_id,
               buyer, labels, transaction_description AS detail, origin, funding
        FROM named WHERE action_day>=? AND action_day<? AND amount>0 AND psc=?
    """,
        [date(year - 1, MONTHS[0], 1), date(year, MONTHS[1], 1), PSC],
    )
    db.execute("""
        CREATE TEMP TABLE eligible AS
        SELECT * FROM positive SEMI JOIN (
          SELECT award FROM positive WHERE award IS NOT NULL
          GROUP BY 1 HAVING count(DISTINCT buyer)=1 AND
            bool_and(coalesce(regexp_full_match(buyer,'[A-Z0-9]{12}'),false))
        ) USING (award);
    """)
    counts = single(
        db,
        """
        SELECT count(*) AS actions, count(*)-count(DISTINCT action_id) AS bad_key,
               count(DISTINCT award) AS awards, countif(award IS NULL) AS blank_award
        FROM positive
    """,
    )
    if counts["bad_key"]:
        raise ValueError("Missing or repeated action key")
    counts.update(
        single(
            db,
            """
        SELECT count(*) AS eligible_actions, count(DISTINCT award) AS eligible,
         count(DISTINCT award) FILTER (nullif(trim(detail),'') IS NOT NULL) AS described,
         count(DISTINCT award) FILTER (funding='097') AS defense_funded,
         count(DISTINCT award) FILTER (origin IN ('CN','CHN')) AS cn_origin,
         count(DISTINCT award) FILTER (origin IN ('US','USA')) AS us_origin,
         count(DISTINCT award) FILTER (NULLIF(trim(origin),'') IS NULL) AS blank_origin
        FROM eligible
    """,
        )
    )
    return counts


def primary(db, year):
    if lock() != json.loads((HERE / "cooling-lock.json").read_text()):
        raise ValueError("Prediction lock mismatch")
    counts = scope(db, year)
    rows = db.execute("SELECT award, labels, detail FROM eligible").fetchall()
    return counts | screen(rows, json.loads((HERE / "models.json").read_text()))


def connect():
    return duckdb.connect(config={"threads": 3, "memory_limit": "8GiB", "temp_directory": ""})


def parent_fields(db, year):
    """After scoring, ask how often a parent label repeats the operating name."""
    return single(
        db,
        """
        WITH hud AS (
          SELECT NULLIF(trim(buyer),'') AS sub_id, NULLIF(trim(owner),'') AS parent_id,
            NULLIF(trim(recipient_parent_name),'') AS standard,
            NULLIF(trim(recipient_parent_name_raw),'') AS raw,
            upper(coalesce(transaction_description,'')) AS detail
          FROM named WHERE amount>0 AND action_day>=? AND action_day<?
            AND (contains(upper(recipient_name),'HUDSON') OR
                 contains(upper(recipient_name_raw),'HUDSON'))
            AND (regexp_replace(upper(recipient_name),'[^A-Z0-9]','','g')
                 IN ('HUDSONTECHNOLOGIESCOMPANY','HUDSONTECHNOLOGIESCO') OR
                 regexp_replace(upper(recipient_name_raw),'[^A-Z0-9]','','g')
                 IN ('HUDSONTECHNOLOGIESCOMPANY','HUDSONTECHNOLOGIESCO'))
        )
        SELECT count(*) AS n, count(standard) AS standard, count(raw) AS raw,
            countif(regexp_replace(upper(standard),'[^A-Z0-9]','','g')
              IN ('HUDSONTECHNOLOGIESCOMPANY','HUDSONTECHNOLOGIESCO')) AS self_standard,
            countif(regexp_replace(upper(raw),'[^A-Z0-9]','','g')
              IN ('HUDSONTECHNOLOGIESCOMPANY','HUDSONTECHNOLOGIESCO')) AS self_raw,
            count(parent_id) AS ids, countif(sub_id=parent_id) AS same_uei,
            countif(contains(detail,'REFRIGERANT')) AS refrigerant_word,
            countif(contains(detail,'CYLINDER')) AS cylinder_word,
            countif(contains(detail,'REFRIGERANT') AND contains(detail,'CYLINDER')) AS both
        FROM hud
        """,
        [date(year - 1, 10, 1), date(year, 4, 1)],
    )


def context(db, year):
    """Separate eligibility from post-score diagnostics and origin codes."""
    period = [date(year - 1, MONTHS[0], 1), date(year, MONTHS[1], 1)]
    views = {"hudson": hudson_test.score(db, year), "hudson_diagnostic": parent_fields(db, year)}
    if views["hudson"]["actions"] != views["hudson_diagnostic"]["n"]:
        raise ValueError("Parent check population drift")
    for key, clause in [("equipment", "psc='4120'"), ("components", "psc='4130'")]:
        views[key] = single(
            db,
            f"""
            WITH base AS (SELECT *, coalesce(upper(trim(transaction_description)),'') AS s
            FROM named WHERE {clause} AND amount>0 AND action_day>=? AND action_day<?)
            SELECT count(DISTINCT award) AS awards,
              count(DISTINCT award) FILTER(origin IN ('CN','CHN')) AS from_cn,
              count(DISTINCT award) FILTER(origin IN ('CN','CHN')
                  AND funding='097' AND country IN ('US','USA')) AS from_cn_us_recipient_defense,
              count(DISTINCT buyer) FILTER(origin IN ('CN','CHN')) AS buyers_from_cn,
              count(DISTINCT award) FILTER(country IN ('CN','CHN')) AS cn_recipient,
              count(DISTINCT award) FILTER(length(s)<=30) AS short,
              count(DISTINCT award) FILTER(regexp_matches(s,'[0-9][A-Z]|[A-Z][0-9]')) AS code_like,
              count(DISTINCT award) FILTER(s LIKE '%AIR CONDITION%') AS air_word,
              count(DISTINCT award) FILTER(origin IN ('CN','CHN')
                  AND s LIKE '%AIR CONDITION%') AS cn_air_word,
              count(DISTINCT award) FILTER(origin='THA' AND s LIKE '%KEYSTONE%'
                  AND regexp_matches(s,'REPAIR|SERVICE|FILTER|PART|KIT|SENSOR')) AS ambiguous
            FROM base
        """,
            period,
        )
    # Same-date label screen, independently of the country field or class.
    views["names"] = results(
        db,
        """
        WITH base AS (
          SELECT *,regexp_replace(upper(recipient_name),'[^A-Z0-9]','','g') AS name_key
          FROM named WHERE amount>0 AND action_day>=? AND action_day<?
        )
        SELECT name_key,count(DISTINCT buyer) AS ids,count(DISTINCT award) AS awards,
          count(DISTINCT award) FILTER(origin IN ('CN','CHN')) AS from_cn,
          count(DISTINCT award) FILTER(origin IN ('US','USA')) AS from_us
        FROM base WHERE name_key IN (
          'DILLAIRCONTROLSPRODUCTSLLC','LEXMARKINTERNATIONALINC','LENOVOUNITEDSTATESINC',
          'KUKAROBOTICSCORPORATION','MIDEAAMERICACORP','MIDEAAMERICACORPORATION'
        ) GROUP BY 1 ORDER BY 1
    """,
        period,
    )
    views["all_products"] = single(
        db,
        """
        SELECT count(DISTINCT award) AS cn_origin,
           count(DISTINCT award) FILTER(country IN ('US','USA')) AS to_us,
           count(DISTINCT award) FILTER(country IN ('CN','CHN')) AS to_cn,
           count(DISTINCT award) FILTER(country IN ('US','USA') AND funding='097') AS to_us_defense
        FROM named WHERE amount>0 AND action_day>=? AND action_day<? AND origin IN ('CN','CHN')
    """,
        period,
    )
    views["product_words"] = results(
        db,
        """
        WITH terms AS (
           SELECT *,regexp_matches(upper(transaction_description),
                    '(^|[^A-Z0-9])THINK[ -]?PAD([^A-Z0-9]|$)') AS product,
                  regexp_matches(upper(transaction_description),
                    '(^|[^A-Z0-9])LENOVO([^A-Z0-9]|$)') AS brand
           FROM named WHERE amount>0 AND action_day>=? AND action_day<?
        )
        SELECT product IS TRUE AS thinkpad,brand IS TRUE AS lenovo,
           count(DISTINCT award) AS awards,count(DISTINCT buyer) AS recipients,
           count(DISTINCT award) FILTER (NOT contains(labels,'LENOVO')) AS absent_name,
           count(DISTINCT award) FILTER (funding='097') AS funded
        FROM terms WHERE product OR brand GROUP BY 1,2 ORDER BY 1,2
    """,
        period,
    )
    # Added after reading the Midea annual report. Never substitute for the
    # precommitted CPSC test. A word in a description need not name a brand.
    views["carrier"] = results(
        db,
        """
        WITH batch AS (
          SELECT *,regexp_replace(upper(recipient_name),'[^A-Z0-9]','','g') AS prime_key,
           regexp_replace(upper(recipient_parent_name),'[^A-Z0-9]','','g') AS parent_key
          FROM named WHERE amount>0 AND action_day>=? AND action_day<?
        ), compared AS (
          SELECT *,prime_key='CARRIERCORPORATION' AS exact_prime,
             parent_key='CARRIERGLOBALCORPORATION' AS exact_parent,
             psc IN ('4120','4130') AS selected,
             regexp_matches(upper(transaction_description),
                '(^|[^A-Z0-9])CARRIER([^A-Z0-9]|$)') AS token
          FROM batch
        )
        SELECT label,count(DISTINCT award) AS awards,
            count(DISTINCT buyer) AS recipient_ids,
            count(DISTINCT award) FILTER (funding='097') AS funded,
            count(DISTINCT award) FILTER (exact_parent) AS global_parent,
            count(DISTINCT award) FILTER (selected) AS cooling,
            count(DISTINCT award) FILTER (selected AND funding='097') AS cooling_funded,
            count(DISTINCT award) FILTER (selected AND origin IN ('CN','CHN')) AS cooling_cn,
            count(DISTINCT award) FILTER (selected AND origin IN ('US','USA')) AS cooling_us,
            count(DISTINCT award) FILTER (selected AND origin='THA') AS cooling_thailand,
            count(DISTINCT award) FILTER (contains(upper(transaction_description),'MIDEA'))
              AS midea_mentioned
        FROM compared CROSS JOIN (VALUES ('corporation'),('group'),('cooling_word')) t(label)
        WHERE CASE label WHEN 'corporation' THEN exact_prime WHEN 'group' THEN exact_parent
            ELSE selected AND token END
        GROUP BY label ORDER BY label
        """,
        period,
    )
    return views


def score(loader):
    periods, extra = {}, {}
    for year in sorted(AUGUST):
        with connect() as db:
            total = loader(db, year)
            periods[str(year)] = {"input_rows": total, **primary(db, year)}
            extra[str(year)] = context(db, year)
    return {
        "periods": periods,
        "decision": decision(periods),
        "exploratory": extra,
        "hudson_parent": hudson_test.decision({y: r["hudson"] for y, r in extra.items()}),
    }


def both(root):
    return score(lambda db, y: populate(db, root, y))
