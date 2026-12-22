"""Compare transaction windows to reported US identities, keeping every unresolved match out."""

import json
import re
from datetime import date

from treasury_inputs import HERE, results


def read_periods():
    rows = json.loads((HERE / "periods.json").read_bytes())
    if not rows or len({r["company"] for r in rows}) != len(rows):
        raise ValueError("Expected one reviewed period per firm")
    for row in rows:
        if not re.fullmatch(r"[0-9a-f]{64}", row["profile_sha256"]):
            raise ValueError("Invalid profile digest")
        if date.fromisoformat(row["opening"]) >= date.fromisoformat(row["closing"]):
            raise ValueError("Invalid transaction dates")
        if not all(
            row[k].startswith("https://")
            for k in ("opening_source", "closing_source", "cross_check")
        ):
            raise ValueError("Missing source")
    return rows


def check(db, periods=None):
    periods = read_periods() if periods is None else periods
    db.execute("""CREATE TEMP TABLE deals(
        firm VARCHAR, opening DATE, closing DATE, fingerprint VARCHAR,
        expected VARCHAR, successor VARCHAR)""")
    fields = ("company", "opening", "closing", "profile_sha256", "report_label", "successor_label")
    db.executemany(
        "INSERT INTO deals VALUES(?,?,?,?,?,?)", [tuple(row[k] for k in fields) for row in periods]
    )
    db.execute((HERE / "owner-periods.sql").read_text())
    return {
        "peers": results(db, (HERE / "peer-counts.sql").read_text()),
        "screen": results(
            db,
            """
          SELECT firm, count(*) AS candidates,
            count(DISTINCT seller) AS candidate_ids,
            countif(era='between') AS between_names,
            countif(anchor) AS profile_matches,
            count(DISTINCT seller) FILTER (anchor) AS anchored_ids,
            count(DISTINCT duns) FILTER (anchor) AS anchored_duns,
            countif(admitted) AS retained,
            countif(admitted AND era='boundary') AS on_close
          FROM reviewed GROUP BY firm ORDER BY firm
        """,
        ),
        "periods": results(
            db,
            """
          SELECT firm, era, count(*) AS reports, count(DISTINCT report) AS report_ids,
            count(DISTINCT fy) AS years, count(DISTINCT award) AS awards,
            count(DISTINCT buyer) AS buyers, count(DISTINCT buyer_parent) AS buyer_parents,
            countif(fund='097') AS defense_funded, countif(anchor) AS same_profile,
            countif(amount>0) AS positive, countif(amount=0) AS zero,
            countif(amount<0) AS negative, sum((amount*100)::BIGINT) AS cents,
            countif(buyer IS NULL OR award IS NULL OR subnumber IS NULL) AS missing_key,
            countif(buyer_parent IS NULL) AS missing_parent,
            countif(starts_with(upper(coalesce(seller_parent,'')),upper(expected)))
              AS expected_label,
            countif(starts_with(upper(coalesce(seller_parent,'')),upper(successor)))
              AS successor_label,
            countif(coalesce(firm_key(seller_parent)=candidate,false)) AS self_label,
            countif(coalesce(it_terms,false)) AS computing_terms,
            count(DISTINCT buyer) FILTER (it_terms) AS buyers_with_terms
          FROM reviewed WHERE admitted GROUP BY firm,era ORDER BY firm,era
        """,
        ),
        "by_fy": results(
            db,
            """
          SELECT firm,fy,count(*) AS reports, count(DISTINCT buyer) AS buyers,
                count(DISTINCT award) AS awards, sum((amount*100)::BIGINT) AS cents
          FROM inside_period GROUP BY firm,fy ORDER BY firm,fy
        """,
        ),
        "numbers": results(
            db,
            """
           WITH numbered AS (
             SELECT firm,buyer,award,subnumber, count(*) AS n,
               min(amount) AS low, max(amount) AS high
             FROM inside_period WHERE buyer IS NOT NULL
               AND award IS NOT NULL AND subnumber IS NOT NULL
             GROUP BY ALL
           )
           SELECT firm,count(*) AS distinct_keys,countif(n>1) AS repeated_keys,
             countif(low<>high) AS amount_changes,max(n) AS maximum_reports,
             sum((low*100)::BIGINT) AS one_low_cents,sum((high*100)::BIGINT) AS one_high_cents
           FROM numbered GROUP BY firm ORDER BY firm
        """,
        ),
        "persistence": results(
            db,
            """
          WITH history AS (
            SELECT firm,buyer,countif(era='before')>0 AS seen_before,
              countif(era='after')>0 AS seen_after,
              count(DISTINCT fy) FILTER (era='between') AS n_fy,
              count(*) FILTER (era='between') AS n,
              sum((amount*100)::BIGINT) FILTER (era='between') AS cents
            FROM reviewed WHERE admitted AND buyer IS NOT NULL GROUP BY firm,buyer
          )
          SELECT firm,count(*) AS buyers,
             countif(n_fy>1) AS repeat_buyers,max(n_fy) AS most_years,
             countif(seen_before) AS also_before,countif(seen_after) AS also_after,
             countif(seen_before AND seen_after) AS earlier_and_later,
             max(n) AS most_reports,max(cents) AS largest_cents,
             sum(cents)-max(cents) AS without_largest_cents
          FROM history WHERE n>0 GROUP BY firm ORDER BY firm
        """,
        ),
    }
