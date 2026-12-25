"""Can the parent link be recovered directly in the two Defense files?"""

import hashlib
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREDICTION = "Each window has a positive award with the subsidiary and parent on the same action."


def lock():
    return {
        "prediction": PREDICTION,
        "prediction_sha256": hashlib.sha256(PREDICTION.encode()).hexdigest(),
        "sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                HERE / "hudson-protocol.md",
                HERE / "hudson_test.py",
                HERE.parent / "production-graph/brand-fields.sql",
                HERE.parent / "production-graph/vintages.py",
            )
        },
    }


def score(db, year):
    # Separate standard and raw fields. No matching across actions.
    row = db.execute(
        """
        WITH base AS (
            SELECT NULLIF(trim(award),'') AS award_key, NULLIF(trim(action_id),'') AS k,
                   buyer, upper(trim(origin)) AS country, recipient_name, recipient_name_raw,
                   recipient_parent_name, recipient_parent_name_raw
            FROM annual WHERE amount>0 AND action_day>=? AND action_day<?
        ), names AS (
            SELECT *,
                regexp_replace(upper(recipient_name),'[^A-Z0-9]','','g') AS s,
                regexp_replace(upper(recipient_name_raw),'[^A-Z0-9]','','g') AS r,
                regexp_replace(upper(recipient_parent_name),'[^A-Z0-9]','','g') AS p,
                regexp_replace(upper(recipient_parent_name_raw),'[^A-Z0-9]','','g') AS q
            FROM base WHERE contains(upper(recipient_name),'HUDSON')
               OR contains(upper(recipient_name_raw),'HUDSON')
        ), tags AS (
            SELECT *,
                ('HUDSONTECHNOLOGIESCO' IN (s,r)
                    OR 'HUDSONTECHNOLOGIESCOMPANY' IN (s,r)) AS sub,
                ('HUDSONTECHNOLOGIESINC' IN (p,q)
                    OR 'HUDSONTECHNOLOGIESINCORPORATED' IN (p,q)) AS parent
            FROM names
        )
        SELECT count(*) AS actions, count(DISTINCT k) AS keys,
            countif(award_key IS NULL) AS missing,
            count(DISTINCT award_key) AS awards,
            count(DISTINCT award_key) FILTER (parent) AS paired,
            count(DISTINCT award_key) FILTER ('HUDSONTECHNOLOGIESCO' IN (s,r)) AS short,
            count(DISTINCT award_key) FILTER ('HUDSONTECHNOLOGIESCOMPANY' IN (s,r)) AS full_name,
            count(DISTINCT buyer) AS recipient_ids,
            count(DISTINCT award_key) FILTER (country IN ('USA','US')) AS us,
            count(DISTINCT award_key) FILTER (country IN ('CHN','CN')) AS cn
        FROM tags WHERE sub
    """,
        [date(year - 1, 10, 1), date(year, 4, 1)],
    )
    (data,) = row.fetchall()
    return dict(zip([x[0] for x in row.description], data, strict=True))


def decision(periods):
    if set(periods) != {"2025", "2026"} or any(
        r["actions"] != r["keys"] or r["missing"] for r in periods.values()
    ):
        return "open"
    return "passes" if all(r["paired"] for r in periods.values()) else "fails"
