"""Compare a reported US recipient against a separate civilian record and a dated registry."""

import json
from pathlib import Path

from treasury_inputs import HERE, file_digest, ingest, results, single, source_lock

from data.collections import cache

NIST = "https://api.usaspending.gov/api/v2/awards/CONT_AWD_1333ND24PNB730103_1341_-NONE-_-NONE-/"
NIST_SHA = "eb137cdfe7c320ab5aabb82671e92fedbdf921af3024205d4dd8ffab64593130"
KUKA = "KUKA Robotics Corporation"
MIDEA = "Midea Group Co., Ltd."


def period_columns():
    # The fixed GLEIF extract has five period slots. Do not use accounting or filing dates.
    def date(field):
        parts = [
            f"""CASE WHEN "Relationship.Period.{i}.periodType"='RELATIONSHIP_PERIOD'
                THEN left("Relationship.Period.{i}.{field}",10)::DATE END"""
            for i in range(1, 6)
        ]
        return "coalesce(" + ",".join(parts) + ")"

    return f"""
        "Relationship.StartNode.NodeID" AS child_id,
        "Relationship.EndNode.NodeID" AS parent_id,
        "Relationship.RelationshipType" AS kind,
        "Relationship.RelationshipStatus" AS status_code,
        "Registration.RegistrationStatus" AS published,
        {date("startDate")} AS since, {date("endDate")} AS until_date
    """


def corroborate(db, record):
    """A name starts the review. Require agreement with the independent UEI and address."""
    r = record["recipient"]
    loc = r["location"]
    if (
        r["recipient_name"].upper() != KUKA.upper()
        or r["parent_recipient_name"].upper() != MIDEA.upper()
    ):
        raise ValueError("Civilian award does not report the expected relationship")
    db.execute(
        """CREATE TEMP TABLE anchor AS
        SELECT ?::VARCHAR AS subject,?::VARCHAR AS registered_name,
               ?::VARCHAR AS line1,?::VARCHAR AS postal,?::VARCHAR AS state_abbr""",
        [
            r["recipient_uei"],
            r["recipient_name"],
            loc["address_line1"],
            loc["zip5"],
            loc["state_code"],
        ],
    )
    db.execute("""
        CREATE TEMP VIEW checked AS
        SELECT s.*, s.seller=a.subject AS exact_uei,
               s.state=a.state_abbr AND left(s.zip,5)=a.postal
                   AND firm_key(s.street)=firm_key(a.line1) AS address_match
        FROM subs s CROSS JOIN anchor a
        WHERE s.area='US' AND s.candidate=firm_key(a.registered_name)
    """)


def parent_check(db, root, scratch):

    lock = source_lock("gleif")
    cache.attach(db, root / "source-cache", lock, "gleif")
    db.execute((HERE / "parents.sql").read_text())
    ingest(
        db,
        cache.verified_files(root / "source-cache", lock)["rr"],
        "periods",
        period_columns(),
        lock["counts"]["rr"],
        "true",
        scratch=scratch,
    )
    nist = Path(root) / "industry/evidence/nist.json"
    if file_digest(nist) != NIST_SHA:
        raise ValueError("Civilian control record differs")
    corroborate(db, json.loads(nist.read_bytes()))
    db.execute("""
        CREATE TEMP TABLE trace AS
        SELECT DISTINCT r.seller, r.kind, r.jurisdiction,p.since,p.until_date
        FROM relationships r JOIN periods p
            ON r.lei=p.child_id AND r.parent_id=p.parent_id AND r.kind=p.kind
        JOIN anchor a ON a.subject=r.seller AND firm_key(a.registered_name)=r.candidate
        WHERE status_code='ACTIVE' AND published='PUBLISHED'
    """)
    return {
        "coverage": single(
            db,
            """
          SELECT (SELECT count(DISTINCT seller) FROM subs
                    WHERE fy=2025 AND area='US') AS us_sellers,
            (SELECT count(DISTINCT seller) FROM candidates) AS unique_name_state,
            count(DISTINCT seller) AS with_parent,
            count(DISTINCT seller) FILTER (jurisdiction='CN') AS cn_candidates
          FROM relationships
        """,
        ),
        "registry": results(
            db,
            """
          SELECT kind,jurisdiction,since::VARCHAR AS since,until_date::VARCHAR AS until_date
          FROM trace ORDER BY 1,2,3,4
        """,
        ),
        "profile": single(
            db,
            """
          SELECT count(*) AS name_reports,countif(exact_uei) AS exact_id,
          countif(exact_uei AND address_match) AS id_and_address,
          count(DISTINCT buyer) FILTER (exact_uei) AS primes,
          count(DISTINCT award) FILTER (exact_uei) AS awards,
          count(DISTINCT report) FILTER (exact_uei) AS report_ids,
          count(DISTINCT fy) FILTER (exact_uei) AS years,
          countif(exact_uei AND fy=2025 AND scope='engineering') AS fy25_engineering,
          countif(exact_uei AND fy=2023 AND scope='robot') AS fy23_robot
          FROM checked
        """,
        ),
        "in_period": single(
            db,
            """
          WITH verified AS (
             SELECT * FROM checked c WHERE exact_uei AND address_match AND EXISTS (
                SELECT 1 FROM trace t WHERE c.seller=t.seller
                  AND t.kind='IS_ULTIMATELY_CONSOLIDATED_BY' AND t.jurisdiction='CN'
                  AND c.reported>=t.since AND (t.until_date IS NULL OR c.reported<=t.until_date)
             )
          )
          SELECT count(*) AS reports, count(DISTINCT buyer) AS primes,
               count(DISTINCT buyer_parent) AS prime_parents,
               count(DISTINCT award) AS awards, countif(fund='097') AS defense_funded,
               countif(fy=2025 AND (award,buyer) IN (SELECT award,buyer FROM matched
                                                     WHERE same_pair)) AS verified_fy25_pairs,
               countif(scope='engineering') AS engineering,
               countif(amount>0) AS positive,countif(amount<0) AS negative,
               sum((amount*100)::BIGINT) AS cents
          FROM verified
        """,
        ),
    }
