"""Check whether the same federal entity reappears in two earlier archive extracts."""

from treasury_inputs import HERE, file_digest, ingest, results

AUGUST = {
    2025: (4489792, "f8b8bb48e7d4652fe271dc39c25352ec058a694a985633f4d76c9b3c830a81d9"),
    2026: (2529673, "a0cb7f4f93f40b22c459045dd0a06e138f25b7c19046966f17e6011fbfdedab5"),
}


def compare(db, root, scratch):
    # Only carry forward one unique recipient UEI per reviewed legal name.
    db.execute("""
        CREATE TEMP TABLE cohort AS
        WITH names AS (
          SELECT label,buyer FROM actions WHERE label IN (
              'DILL AIR CONTROLS PRODUCTS LLC','LENOVO (UNITED STATES) INC.')
          UNION ALL SELECT registered_name,subject FROM anchor
        )
        SELECT CASE label
                    WHEN 'DILL AIR CONTROLS PRODUCTS LLC' THEN 'valves'
                    WHEN 'LENOVO (UNITED STATES) INC.' THEN 'servers'
                    WHEN 'KUKA ROBOTICS CORPORATION' THEN 'robotics'
               END AS example, min(buyer) AS buyer
        FROM names GROUP BY label
        HAVING count(DISTINCT valid_uei(buyer))=1 AND countif(valid_uei(buyer) IS NULL)=0;
        CREATE TEMP TABLE december AS
            SELECT example,transaction_key,amount,buyer,award,origin,parent_name
            FROM actions JOIN cohort USING (buyer);
    """)
    if db.execute("SELECT count(DISTINCT buyer) FROM cohort").fetchall() != [(3,)]:
        raise ValueError("Recipient identity changed")
    comparisons = {}
    for year, (n, digest) in AUGUST.items():
        archive = root / "industry/august" / f"FY{year}_097_Contracts_Full_20260806.zip"
        if file_digest(archive) != digest:
            raise ValueError("Archive vintage differs")
        ingest(
            db,
            archive,
            "older",
            (HERE / "prime-fields.sql").read_text(),
            n,
            f"awarding_agency_code='097' AND action_date_fiscal_year='{year}'",
            scratch=scratch,
        )
        comparisons[str(year)] = results(
            db,
            """
            SELECT c.example,count(a.transaction_key) AS actions,
                count(DISTINCT a.award) AS awards,
                count(DISTINCT a.award) FILTER (a.amount>0) AS positive_awards,
                countif(a.amount<0) AS negative,countif(a.amount=0) AS zero,
                sum((a.amount*100)::BIGINT) AS net_cents,
                countif(a.origin IN ('CN','CHN')) AS cn_origin,
                countif(a.parent_name='SHANGHAI BAOLONG AUTOMOTIVE CORPORATION') AS baolong
            FROM cohort c LEFT JOIN older a USING (buyer)
            GROUP BY 1 ORDER BY 1
        """,
        )
        if year == 2025:
            comparisons["field_values"] = results(
                db,
                """
                SELECT source_name, ownership, ownership_code, count(*) AS actions
                FROM (
                    SELECT 'august' AS source_name,ownership,ownership_code FROM older
                    UNION ALL SELECT 'december',ownership,ownership_code FROM actions
                ) GROUP BY 1,2,3 ORDER BY 1,2,3
            """,
            )
            comparisons["all_pairs"] = results(db, (HERE / "revisions.sql").read_text())[0]
            comparisons["same_fiscal_year"] = results(
                db,
                """
                SELECT d.example,count(*) AS december_actions,
                    count(o.transaction_key) AS same_transaction_buyer_award,
                    countif(d.amount=o.amount) AS same_amount,
                    countif(o.transaction_key IS NOT NULL AND
                        d.parent_name IS NOT DISTINCT FROM o.parent_name) AS same_parent_name,
                    countif(o.transaction_key IS NOT NULL AND
                        d.origin IS NOT DISTINCT FROM o.origin) AS same_origin
                FROM december d LEFT JOIN older o USING (transaction_key,buyer,award)
                GROUP BY 1 ORDER BY 1
            """,
            )
        db.execute("DROP TABLE older")
    return comparisons
