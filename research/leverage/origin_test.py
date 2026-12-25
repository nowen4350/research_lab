"""Locked origin-field check on a documented historical case."""

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = "https://files.usaspending.gov/award_data_archive/FY2019_097_Contracts_Full_20261206.zip"
PREDICTION = "The unique eligible action has a US origin code."
FIELDS = "recipient_country_code AS country, country_of_product_or_service_origin_code AS origin"


def lock():
    return {
        "source": SOURCE,
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [
                HERE / "origin-protocol.md",
                HERE / "origin_test.py",
                HERE.parent / "production-graph/brand-fields.sql",
            ]
        },
    }


def decision(row):
    if (
        row["matches"] != 1
        or row["awards"] != 1
        or row["usable"] != 1
        or not (row["term"] or row["code"])
    ):
        return "open"
    if row["us"] == 1:
        return "passes"
    return "fails" if row["known"] else "open"


def score(db):
    rel = db.execute("""
        WITH flags AS (
            SELECT *,
                abs(date_diff('day', DATE '2019-01-07',action_day)) <= 31 AS timely,
                amount BETWEEN 246000 AND 248000 AS near_amount,
                regexp_replace(upper(coalesce(recipient_name,'')),'[^A-Z0-9]','','g')='TONERCONNECTLLC'
                  OR regexp_replace(upper(coalesce(recipient_name_raw,'')),'[^A-Z0-9]','','g')
                  ='TONERCONNECTLLC' AS name_hit,
                regexp_matches(upper(transaction_description),'FORK[ -]?LIFT') AS product,
                nullif(trim(award),'') AS award_key,
                upper(nullif(trim(origin),'')) AS source_country
            FROM annual
        ), eligible AS (
            SELECT * FROM flags WHERE timely AND near_amount AND name_hit
        )
        SELECT count(*) AS matches,count(DISTINCT award_key) AS awards,
            countif(nullif(trim(action_id),'') IS NOT NULL AND award_key IS NOT NULL) AS usable,
            countif(product) AS term,countif(psc='3930') AS code,
            countif(source_country IN ('USA','US')) AS us,count(source_country) AS known,
            countif(source_country IN ('CHN','CN')) AS china,
            countif(country IN ('USA','US')) AS us_recipient,
            countif(amount=247000) AS exact_amount,
            countif(action_day=DATE '2019-01-07') AS exact_date,
            (SELECT count(DISTINCT award_key) FROM flags WHERE name_hit) AS name_only,
            (SELECT count(DISTINCT award_key) FROM flags WHERE near_amount) AS amount_only,
            (SELECT count(DISTINCT award_key) FROM flags
             WHERE timely AND near_amount) AS date_amount
        FROM eligible
    """)
    (data,) = rel.fetchall()
    values = dict(zip([x[0] for x in rel.description], data, strict=True))
    return {**values, "decision": decision(values)}
