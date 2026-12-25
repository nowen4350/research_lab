"""Independent origin comparison. Keep the FY2019 lock separate from cooling."""

import hashlib
import json
from pathlib import Path

import duckdb
import origin_test
import payment_test
from treasury_inputs import ingest

HERE = Path(__file__).resolve().parent


def collect(root):
    arc = json.loads((HERE / "origin-source.json").read_bytes())["archive"]
    protocol = json.loads((HERE / "origin-lock.json").read_bytes())
    if arc["url"] != origin_test.SOURCE or origin_test.lock() != protocol:
        raise ValueError("Origin protocol changed")
    if payment_test.lock() != json.loads((HERE / "payment-lock.json").read_bytes()):
        raise ValueError("Payment protocol changed")
    src = root / "contracts19.zip"
    with src.open("rb") as stream:
        if (
            src.stat().st_size != arc["bytes"]
            or hashlib.file_digest(stream, "sha256").hexdigest() != arc["sha256"]
        ):
            raise ValueError("Wrong Treasury archive")
    other = HERE.parent / "production-graph"
    ram = Path("/dev/shm")
    with duckdb.connect(config={"threads": 4, "memory_limit": "5GB"}) as db:
        ingest(
            db,
            src,
            "annual",
            (other / "brand-fields.sql").read_text()
            + ","
            + origin_test.FIELDS
            + """,
            upper(product_or_service_code_description) AS class_text,
            upper(prime_award_base_transaction_description) AS base_text,
            upper(awarding_sub_agency_name) AS authority""",
            arc["rows"],
            "awarding_agency_code='097' AND action_date_fiscal_year='2019'",
            scratch=ram if ram.is_dir() else None,
        )
        return {
            "actions": arc["rows"],
            "case": origin_test.score(db),
            "exploratory": checks(db),
            "payment": payment_test.score(db),
            "payment_context": payment_context(db),
        }


def checks(db):
    """Separate exploratory cross-checks, without descriptions or identifying award fields."""
    relation = db.execute("""
        WITH n AS (
            SELECT *,regexp_replace(upper(coalesce(recipient_name,'')),'[^A-Z0-9]','','g')
                         ='TONERCONNECTLLC'
                  OR regexp_replace(upper(coalesce(recipient_name_raw,'')),'[^A-Z0-9]','','g')
                         ='TONERCONNECTLLC' AS label,
                   upper(transaction_description) AS info
            FROM annual
        ), rows_in AS (
            SELECT * FROM n WHERE abs(date_diff('day',DATE '2019-01-07',action_day))<=31
                AND amount BETWEEN 246000 AND 248000
        ), selected AS (
            SELECT * FROM rows_in WHERE label
        )
        SELECT
            (SELECT count(DISTINCT award) FROM rows_in
                WHERE regexp_matches(info,'FORK[ -]?LIFT')) AS product_date_amount,
            countif(round(amount,-3)=247000) AS nearest_thousand,
            countif(abs(amount-247000)<=100) AS within_100,
            countif(regexp_matches(info,'(^|[^A-Z0-9])(2|TWO)([^A-Z0-9]|$)')) AS two_token,
            countif(regexp_matches(info,'FD[ -]?150')) AS model_token,
            countif(regexp_matches(info,'CHINA|CHINESE')) AS china_token,
            countif(regexp_matches(info,'RENT|LEASE|REPAIR|SERVICE')) AS service_word,
            countif(coalesce(psc,'')!='') AS has_class,
            (SELECT count(*) FROM annual SEMI JOIN selected USING(award)) AS all_actions,
            (SELECT countif(origin IN ('CHN','CN')) FROM annual SEMI JOIN selected USING(award))
                AS other_origin_lead
        FROM selected
    """)
    (rows,) = relation.fetchall()
    return dict(zip([v[0] for v in relation.description], rows, strict=True))


def payment_context(db):
    """Post-score checks on the exact amount without conditioning on description."""
    row = db.execute("""
        SELECT count(*) AS matched_amount,
            countif(contains(authority,'NAVY')) AS navy,
            countif(contains(class_text,'ANTENNA')) AS has_term_in_class,
            countif(contains(base_text,'ANTENNA')) AS has_term_in_base,
            countif(NULLIF(trim(transaction_description),'') IS NOT NULL) AS has_description,
            countif(regexp_matches(upper(transaction_description),
                            '(^|[^0-9])450([^0-9]|$)')) AS units_token,
            (SELECT countif(contains(upper(transaction_description),'ANTENNA')) FROM annual
                WHERE contains(class_text,'ANTENNA')) AS term_in_description_given_class,
            (SELECT countif(contains(class_text,'ANTENNA')) FROM annual) AS term_in_class
        FROM annual WHERE amount=165109.50
    """)
    (counts,) = row.fetchall()
    return dict(zip([x[0] for x in row.description], counts, strict=True))
