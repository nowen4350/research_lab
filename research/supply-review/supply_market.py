"""Private investigation queues and disjoint linkage coverage for each fiscal year."""

from agreements import agreements
from chain_views import activity, file_for, procure, reference, single, sql
from ledger_inputs import projection


def attach_subs(db, root, year, paths):
    if year not in (2024, 2025, 2026) or len(paths) != year - 2023:
        raise ValueError("Supply all prime years through the report year")
    name = {2024: "subawards24.zip", 2025: "subawards.zip", 2026: "subawards26.zip"}[year]
    path = projection(db, root / "raw", root / "cache", name)
    relate(db, path, paths)


def relate(db, path, paths):
    reference(db, path, "sub_actions")
    db.read_parquet([str(p) for p in paths]).create_view("observed_primes", replace=True)
    sql(db, "subcontract")
    sql(db, "safeguards")
    sql(db, "crosscheck")
    db.execute("""CREATE OR REPLACE TEMP TABLE recurrence(
       psc VARCHAR,industry VARCHAR,supplier VARCHAR,same BOOLEAN,different BOOLEAN,
       again BOOLEAN,observed BOOLEAN)""")


def coverage(db):
    funnel = single(
        db,
        """SELECT count(*) AS reports,countif(obligation>0) AS positive,
      countif(obligation>0 AND nullif(award,'') IS NOT NULL AND nullif(sub_no,'') IS NOT NULL)
         AS keyed,
      (SELECT sum(positive_rows)::BIGINT FROM sub_paths) AS accounted,
      (SELECT count(*) FROM sub_paths) AS report_keys,
      (SELECT count(DISTINCT supplier) FROM sub_paths WHERE status='eligible') AS suppliers,
      (SELECT count(DISTINCT award) FROM sub_paths WHERE status='eligible') AS contracts,
      (SELECT count(DISTINCT prime_uei) FROM sub_paths WHERE status='eligible') AS primes,
      (SELECT count(DISTINCT supplier) FROM shared) AS shared_suppliers,
      (SELECT count(DISTINCT supplier) FROM shared
         WHERE all_parents AND reported_parents>=2) AS shared_after_labels
      FROM sub_actions""",
    )
    funnel["status"] = dict(
        db.execute("""SELECT status,count(*) FROM sub_paths
                                GROUP BY status ORDER BY status""").fetchall()
    )
    size = single(
        db,
        """SELECT count(*) AS rows,countif(obligation>0 AND award IS NOT NULL AND
         in_scope(psc,industry)) AS included_actions,
      (SELECT count(*) FROM grouped_awards) AS keys_before_check,
      (SELECT count(*) FROM awards) AS keys,
      (SELECT count(DISTINCT award) FROM awards) AS awards,
      (SELECT count(DISTINCT uei) FROM awards) AS prime_ids,
      (SELECT count(DISTINCT award) FROM mentions) AS named_awards
      FROM current_actions""",
    )
    pairs = single(
        db,
        """SELECT count(*) AS pairs,countif(few_recipients) AS few,
        countif(few_offers) AS thin, countif(few_offers AND few_recipients) AS both,
        countif(few_offers AND few_recipients AND small_majority) AS all_three,
        countif(few_recipients AND known<5) AS few_unobserved,
        countif(known>=5) AS enough_offers,
        countif(few_recipients AND few_arrangements) AS reused,
        countif(changing_parent>0) AS parent_changes,
        countif(families<=3 AND recipients>3) AS consolidated,
        countif(families>3 AND recipients<=3) AS split,
        countif(with_sub>0) AS any_sub,countif(reporting_primes>=2) AS two_primes,
        countif(shared_subs>0) AS shared_sub,countif(shared_parent_check>0) AS shared_checked,
        countif(stable_shared>0) AS shared_stable,
        countif(sub_common_word>0) AS common_word,
        countif(sub_common_description>0) AS common_description,
        countif(names_below>0) AS named_below,countif(named_awards>0) AS named,
        countif(named_awards=0 AND names_below>0) AS added_by_subs,
        countif(materials>0) AS mapped,countif(majority) AS majority,
        countif(mentioned) AS mapped_and_named,
        (SELECT count(DISTINCT (psc,industry)) FROM prompts) AS any_check
        FROM pair_review""",
    )
    if (
        not size["keys"]
        or not pairs["pairs"]
        or not funnel["contracts"]
        or funnel["keyed"] != funnel["accounted"]
        or sum(funnel["status"].values()) != funnel["report_keys"]
    ):
        raise ValueError("Empty or incomplete procurement graph")
    prompts = dict(db.execute("SELECT next_check,count(*) FROM prompts GROUP BY 1").fetchall())
    return {"purchases": size, "subawards": funnel, "reviews": pairs, "prompts": prompts}


def market(db, root, year):
    paths = [file_for(db, root, y) for y in range(2024, year + 1)]
    procure(db, paths[-1])
    features = activity(db, year)
    attach_subs(db, root, year, paths)
    counts = coverage(db)
    earlier = [file_for(db, root, y) for y in (2022, 2023)]
    counts["vehicles"] = agreements(db, earlier + paths, year)
    if len(features) != counts["reviews"]["pairs"]:
        raise ValueError("Fan-out changed the prior population")
    return counts
