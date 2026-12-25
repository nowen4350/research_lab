"""Historical replication with an exact amount. Never select cases using the origin."""

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = "https://www.bis.gov/media/documents/vizocom-ict-final-order-2-24-2026.pdf"
PREDICTION = "The unique candidate has US origin."


def lock():
    return {
        "order": ORDER,
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                HERE / "payment-protocol.md",
                HERE / "payment_test.py",
                HERE / "origin_test.py",
                HERE.parent / "production-graph/brand-fields.sql",
            )
        },
    }


def decision(row):
    if row["matches"] != 1 or row["usable"] != 1 or row["term"] != 1 or not row["known"]:
        return "open"
    return "passes" if row["us"] == 1 else "fails"


def score(db):
    relation = db.execute("""
        WITH flags AS (
            SELECT award,NULLIF(trim(action_id),'') AS k, upper(NULLIF(trim(origin),'')) AS o,
                upper(trim(country)) AS address,
                amount=165109.50 AS paid,
                regexp_replace(upper(recipient_name),'[^A-Z0-9]','','g') LIKE 'VIZOCOM%'
                  OR regexp_replace(upper(recipient_name_raw),'[^A-Z0-9]','','g') LIKE 'VIZOCOM%'
                  AS named,
                action_day BETWEEN DATE '2018-10-01' AND DATE '2019-05-22' AS timely,
                contains(upper(transaction_description),'ANTENNA') AS product
            FROM annual
        ), selected AS (
            SELECT * FROM flags WHERE paid AND named AND timely
        )
        SELECT count(*) AS matches, countif(NULLIF(trim(award),'') IS NOT NULL AND k IS NOT NULL)
            AS usable, countif(product) AS term,
            count(o) AS known, countif(o IN ('US','USA')) AS us,
            countif(o IN ('CN','CHN')) AS china, countif(address IN ('US','USA')) AS us_recipient,
            (SELECT count(*) FROM flags WHERE paid) AS amount_only,
            (SELECT count(*) FROM flags WHERE named) AS name_only,
            (SELECT count(*) FROM flags SEMI JOIN selected USING(award)) AS all_actions,
            (SELECT countif(o IN ('CN','CHN')) FROM flags SEMI JOIN selected USING(award))
             AS any_cn_actions
        FROM selected
    """)
    (row,) = relation.fetchall()
    values = dict(zip([x[0] for x in relation.description], row, strict=True))
    return {**values, "decision": decision(values)}
