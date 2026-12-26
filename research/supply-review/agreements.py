"""Separate prior agreement competitions from standalone orders. Preserve all unresolved cases."""

from chain_views import single, sql


def agreements(db, paths, year=None):
    db.read_parquet([str(p) for p in paths]).create_view("vehicle_history", replace=True)
    db.execute("""CREATE OR REPLACE TEMP TABLE original_bases AS
        SELECT action_id,award,signed_day,modification,psc,industry,uei,offers,office,solicitation
        FROM vehicle_history WHERE starts_with(award,'CONT_IDV_') AND modification='0' """)
    db.execute("CREATE OR REPLACE TEMP VIEW agreement_bases AS FROM original_bases")
    sql(db, "agreements")
    previous = summary(db)
    if year is None:
        return previous
    if db.execute(
        "SELECT count(*) FROM original_bases JOIN base_supplement USING(action_id)"
    ).fetchall()[0][0]:
        raise ValueError("Agreement supplements overlap the original files")
    db.execute(
        """CREATE OR REPLACE TEMP TABLE dated_bases AS
       FROM base_supplement WHERE signed_day < ?::DATE""",
        [f"{year}-10-01"],
    )
    db.execute("""CREATE OR REPLACE TEMP VIEW agreement_bases AS
       FROM original_bases UNION ALL FROM dated_bases""")
    sql(db, "agreements")
    counts = summary(db)
    if counts["orders"] != previous["orders"] or counts["agreements"] != previous["agreements"]:
        raise ValueError("Extra history changed current purchases")
    return {**counts, "defense_since_2022": previous}


def summary(db):
    status = dict(db.execute("SELECT result,count(*) FROM traced GROUP BY result").fetchall())
    checked = single(
        db,
        """SELECT count(*) AS pairs,countif(referenced>0) AS any_reference,
            countif(one_base+multi_base>0) AS observed,
            countif(one_base>0) AS any_one,countif(multi_base>0) AS any_multiple,
            countif(one_base>0 AND multi_base>0) AS both,
            countif(explained=awards) AS full,
            countif(explained=awards AND multi_base=0) AS full_one,
            countif(explained=awards AND one_base=0) AS full_multiple,
            countif(explained=awards AND one_base=1 AND multi_base=0) AS single_one,
            countif(explained=awards AND multi_base=1 AND one_base=0) AS single_multiple
        FROM pair_review JOIN vehicle_review USING(psc,industry)
        WHERE few_recipients AND known<5""",
    )
    n, keys = db.execute(
        "SELECT count(arrangement),count(DISTINCT arrangement) FROM awards"
    ).fetchall()[0]
    if sum(status.values()) != n or checked["observed"] != (
        checked["any_one"] + checked["any_multiple"] - checked["both"]
    ):
        raise ValueError("Unaccounted agreement links")
    breakdown = dict(
        db.execute("""SELECT result,count(*) FROM traced
       JOIN pair_review USING(psc,industry)
       WHERE few_recipients AND known<5 GROUP BY result""").fetchall()
    )
    return {
        "orders": n,
        "agreements": keys,
        "status": status,
        "few_without_bids": checked,
        "orders_in_those_pairs": breakdown,
    }
