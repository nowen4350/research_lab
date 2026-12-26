"""Interactive local questions. A material can have several unrelated markets."""

import re

from chain_views import results, single
from forms_review import rules


def queue(db, rule, limit):
    predicates = {
        "qualify": "coalesce(check_bidders OR check_base OR check_sub,false)",
        "bids": "known >= 20",
        "shared": "stable_shared > 0",
        "renewals": "few_recipients AND few_arrangements AND known<5",
        "sources": "names_below>0 OR named_awards>0",
    }
    order = {
        "qualify": "psc",
        "bids": "(one_bid+2)/(known+4) DESC, known DESC",
        "shared": "new_keys DESC,repeated DESC,sub_common_word DESC,stable_shared DESC",
        "renewals": "(explained=awards AND multi_base=0) DESC,arrangements,awards DESC",
        "sources": "(names_below>0) DESC, names_below DESC, named_awards DESC",
    }
    if not 1 <= limit <= 100:
        raise ValueError("Choose one to 100 cases")
    # Only fixed expressions are interpolated. No award or supplier is ranked by presumed harm.
    rows = results(
        db,
        f"""SELECT psc,industry,awards,recipients,families,arrangements,known,
        one_bid,p.small_majority,stable_shared,sub_common_word,sub_common_description,
        named_awards,names_below,referenced,one_base,multi_base,explained,
        coalesce(reused,0) AS repeated,coalesce(fresh,0) AS new_keys,
        coalesce(check_bidders,false) AS check_bidders, coalesce(check_base,false) AS check_base,
        coalesce(check_sub,false) AS check_sub,count(*) OVER () AS available
        FROM pair_review p JOIN vehicle_review USING(psc,industry)
        LEFT JOIN referrals USING(psc,industry) LEFT JOIN (
          SELECT psc,industry,countif(same) AS reused,countif(different) AS fresh
          FROM recurrence GROUP BY psc,industry
        ) r USING(psc,industry) WHERE {predicates[rule]}
        ORDER BY {order[rule]},psc,industry LIMIT ?""",
        [limit],
    )
    if not rows:
        raise ValueError("No supported reviews in this queue")
    if rule == "qualify":
        for r in rows:
            r["verify"] = reasons(r)
    return rows


TASKS = {
    "check_bidders": "Check which producers passed inspection and why others did not bid.",
    "check_base": "Before renewal verify an independent source for the same specification.",
    "check_sub": "Compare part, site and line across primes. Release the lead if roles differ.",
}


def reasons(row):
    return [msg for test, msg in TASKS.items() if row[test]]


def referrals(db):
    totals = single(
        db,
        """SELECT count(*) AS distinct_pairs,
      count(*) FILTER (WHERE check_bidders) AS check_bidders,
      count(*) FILTER (WHERE check_base) AS check_base,
      count(*) FILTER (WHERE check_sub) AS check_sub,
      count(*) FILTER (WHERE small_majority) AS small_majority,
      count(*) FILTER (WHERE check_sub AND (check_base OR check_bidders)) AS overlap
      FROM referrals""",
    )
    if totals["distinct_pairs"] != sum(totals[k] for k in TASKS) - totals["overlap"]:
        raise ValueError("Duplicate inspections")
    return totals


def sectors(db):
    """Compare each subsector to its reporting population. Do not count paths as markets."""
    rows = results(
        db,
        """WITH previous AS (
          SELECT psc,industry,bool_or(observed) AS observable,
                 bool_or(different) AS other_keys FROM recurrence GROUP BY psc,industry
        )
        SELECT left(industry,3) AS naics,
               count(p.psc) AS markets,count(*) FILTER (WHERE p.reporting_primes>=2) AS reporting,
               count(*) FILTER (WHERE p.stable_shared>0) AS shared,
               count(a.psc) AS prior_shared,
               count(*) FILTER (WHERE a.observable) AS prior_observable,
               count(*) FILTER (WHERE a.other_keys) AS repeated,count(v.psc) AS reviews,
               count(*) FILTER (WHERE v.check_bidders) AS check_bidders,
               count(*) FILTER (WHERE v.check_base) AS check_base
        FROM pair_review p FULL JOIN previous a USING(psc,industry)
        LEFT JOIN referrals v USING(psc,industry) GROUP BY 1 ORDER BY 1""",
    )
    if not rows:
        raise ValueError("Empty industry coverage")
    return {r.pop("naics"): r for r in rows}


def company(db, key, limit):
    """Follow one identifier. Reported names are labels and never join keys."""
    if not re.fullmatch("[A-Z0-9]{12}", key) or key == "000000000000" or not 1 <= limit <= 100:
        raise ValueError("Use a twelve-character UEI and limit between 1 and 100")
    labels = results(
        db,
        "SELECT role,label FROM entities WHERE uei=? ORDER BY role,label",
        [key],
    )
    volume = single(
        db,
        """SELECT (SELECT count(DISTINCT award) FROM contracts WHERE uei=?) AS awards,
          (SELECT count(*) FROM sub_paths WHERE supplier=? AND status='eligible') AS reports,
          (SELECT count(DISTINCT owner) FROM contracts WHERE uei=?) AS prime_parent_ids""",
        [key, key, key],
    )
    records = results(
        db,
        """SELECT DISTINCT c.material,p.item,p.award,p.action_id,p.origin,
             p.signed_day::VARCHAR AS day,c.scope,c.code
           FROM purchase_forms p JOIN crosswalk c USING(item)
           WHERE p.uei=? ORDER BY day,p.action_id,c.code""",
        [key],
    )
    activity = results(
        db,
        """WITH entries AS (
          SELECT 'prime' AS role,award,psc,industry,NULL AS report
          FROM contracts WHERE uei=?
          UNION ALL
          SELECT 'sub',award,psc,industry,sub_no FROM sub_paths
          WHERE supplier=? AND status='eligible'
        )
        SELECT *,count(*) OVER () AS available FROM entries
        ORDER BY role,psc,industry,award,report LIMIT ?""",
        [key, key, limit],
    )
    if not (labels or records or activity):
        raise ValueError("No direct records for this UEI")
    return {
        "uei": key,
        "reported_labels": labels,
        "counts": volume,
        "contracts": activity,
        "named_forms": records,
        "limit": "A recipient may be a reseller. Codes are candidate forms, not shipment evidence.",
    }


def dossier(db, material):
    m = single(db, "SELECT * FROM minerals_map WHERE lower(material)=lower(?)", [material])
    key = m["material"]
    direct = results(
        db,
        """SELECT DISTINCT c.item,c.scope,p.award,p.change,
        p.uei,p.signed_day::VARCHAR AS day,p.origin,p.action_id
        FROM purchase_forms p JOIN crosswalk c USING(item)
        WHERE c.material=? ORDER BY day,p.action_id""",
        [key],
    )
    bilateral = results(
        db,
        """SELECT c.item,c.scope,b.code,b.description,b.unit,b.amount,b.high,b.leader,b.period
        FROM by_form b LEFT JOIN crosswalk c USING(material,code)
        WHERE material=? AND period IN (SELECT previous FROM comparison
                  UNION ALL SELECT current_period FROM comparison)
        ORDER BY c.item,b.code,b.period""",
        [key],
    )
    broad = single(
        db,
        """SELECT (SELECT count(DISTINCT industry) FROM uses WHERE material=?)
       AS historical_industries,(SELECT count(DISTINCT award) FROM mentions WHERE material=?)
       AS prime_mentions,(SELECT count(DISTINCT (award,sub_no)) FROM sub_mentions
       WHERE material=?) AS sub_mentions,(SELECT count(*) FROM same_word WHERE material=?)
       AS shared_words""",
        [key] * 4,
    )
    matches = results(
        db,
        """SELECT DISTINCT w.waiver,w.kind,w.status,w.determination,w.urgency,v.bids,
             w.signed::VARCHAR AS day
        FROM purchase_forms p JOIN contracts a USING(award)
        JOIN crosswalk c USING(item)
        JOIN waiver_links l ON
             a.arrangement=split_part(l.award,'_',4)||':'||split_part(l.award,'_',3)
        JOIN waivers w ON w.waiver=l.waiver
        JOIN agreements v ON a.arrangement=v.arrangement AND v.instrument=l.award
          AND v.records=1 AND v.recipient=p.uei AND v.signed_day<=p.signed_day
          AND v.psc=a.psc AND v.industry=a.industry AND v.psc=w.psc AND v.industry=w.industry
        WHERE c.material=? AND l.via='instrument' AND l.same_day AND l.same_pair
          AND l.uei=p.uei AND split_part(l.award,'_',2)='IDV'
        ORDER BY day,w.waiver""",
        [key],
    )
    records = results(
        db,
        """SELECT DISTINCT p.award,v.instrument,v.solicitation,
             v.signed_day::VARCHAR AS established,v.bids,v.recipient
        FROM purchase_forms p JOIN crosswalk c USING(item)
        JOIN traced t USING(award) JOIN agreements v USING(arrangement)
        WHERE c.material=? AND t.result IN ('one','multiple','no count')
          AND p.uei=v.recipient
        ORDER BY p.award,v.instrument""",
        [key],
    )
    return {
        "national": m,
        "agreements": records,
        "leads": broad,
        "named_records": direct,
        "signed_agreements": matches,
        "customs_context": bilateral,
        "limit": "No link assigns a customs shipment to a firm or shows accepted delivery.",
    }


def breadth(db):
    return single(
        db,
        """SELECT count(*) AS recipients,count(*) FILTER (WHERE forms>1) AS several_forms,
        count(*) FILTER (WHERE materials>1) AS several_materials,
        coalesce(sum(actions),0)::BIGINT AS identified_actions,
        coalesce(sum(awards),0)::BIGINT AS award_recipient_pairs,
        coalesce(sum(awards) FILTER (WHERE materials>1),0)::BIGINT AS cross_material_pairs
        FROM named_recipients""",
    )


def actions(db):
    """Evidence requests, kept separate from the probability of a shortage."""
    fields = results(
        db,
        """SELECT DISTINCT c.item,c.material,c.scope,p.origin,p.change,
                 p.award,p.uei,a.arrangement,n.materials
        FROM purchase_forms p JOIN crosswalk c USING(item)
        LEFT JOIN named_recipients n ON n.uei=p.uei
        LEFT JOIN contracts a USING(award) ORDER BY c.item,p.award""",
    )
    buckets = {}
    for row in fields:
        buckets.setdefault(row["item"], []).append(row)
    durable = results(
        db,
        """SELECT DISTINCT item FROM crosswalk JOIN
          (SELECT code FROM by_form WHERE period IN (SELECT previous FROM comparison
                  UNION ALL SELECT current_period FROM comparison) GROUP BY code
          HAVING count(*)=2 AND bool_and(2*high>amount) AND min(leader)=max(leader)) USING(code)""",
    )
    persistent = {q["item"] for q in durable}
    covered = {
        r["code"]
        for r in results(
            db,
            """SELECT code FROM by_form WHERE period=
          (SELECT current_period FROM comparison)""",
        )
    }
    outputs = {}
    for item, rows in sorted(buckets.items()):
        _, name, scope, codes = rules()[item]
        tests = []
        if any((r["materials"] or 0) > 1 for r in rows):
            tests.append(
                "Check each producer and feed separately across this recipient's materials"
            )
        if any(r["arrangement"] == "9700:SP800025D0007" for r in rows):
            tests.append("Obtain lot-level feed certificates and a second-feed acceptance trial")
        if any(r["arrangement"] == "9700:SP800026D0007" for r in rows):
            tests.append("Check a second producer against prior lot certificates and assay limits")
        if any(r["origin"] and r["origin"] != "USA" for r in rows):
            tests.append("Verify the recorded product origin against the accepted lot")
        if item in persistent:
            tests.append("Check an independently qualified source and its dated available quantity")
        if not codes or set(codes) - covered:
            tests.append("Resolve the customs form or code revision before inferring exposure")
        elif scope != "same form":
            tests.append("Verify grade and customs classification on the invoice")
        if all(r["change"] != "0" for r in rows):
            tests.append("Find the original competition before counting offers")
        tests.append("Verify receipts against the order schedule")
        outputs[item] = {
            "material": name,
            "scope": scope,
            "awards": len({r["award"] for r in rows}),
            "observed_recipient_ids": len({r["uei"] for r in rows if r["uei"]}),
            "persistent_line": item in persistent,
            "checks": tests,
        }
    return outputs


def profile(db, key, limit):
    """Prioritize questions. Keep the different kinds of evidence on separate paths."""
    if not re.fullmatch("[0-9]{4}-3[1-3][0-9]{4}", key) or not 1 <= limit <= 100:
        raise ValueError("Use a product-industry pair and a limit from 1 to 100")
    binding = key.split("-")
    rows = results(
        db,
        """SELECT * FROM pair_review JOIN vehicle_review USING(psc,industry)
           WHERE psc=? AND industry=?""",
        binding,
    )
    if rows:
        (selected,) = rows
    else:
        selected = single(
            db,
            """SELECT count(*) AS awards,count(DISTINCT uei) AS recipients
           FROM contracts WHERE psc=? AND industry=?""",
            binding,
        )
        if selected["awards"] == 0:
            raise ValueError("This pair has no included awards")
        if selected["awards"] >= 10:
            raise ValueError("Missing review data for an eligible pair")
        selected.update(psc=binding[0], industry=binding[1])
    checks = results(
        db,
        "SELECT next_check FROM prompts WHERE psc=? AND industry=? ORDER BY next_check",
        binding,
    )
    traces = results(
        db,
        """SELECT t.result,t.arrangement,v.instrument,v.signed_day::VARCHAR AS day,
           v.bids,count(*) AS orders,count(*) OVER() AS available
           FROM traced t LEFT JOIN agreements v USING(arrangement)
           WHERE t.psc=? AND t.industry=?
           GROUP BY t.result,t.arrangement,v.instrument,v.signed_day,v.bids
           ORDER BY orders DESC,t.arrangement,t.result LIMIT ?""",
        [*binding, limit],
    )
    common = results(
        db,
        """SELECT c.supplier,c.parents,coalesce(r.same,false) AS seen_again,
           coalesce(r.different,false) AS other_keys,
           count(*) OVER() AS available
           FROM common_roles c LEFT JOIN recurrence r USING(psc,industry,supplier)
           WHERE c.psc=? AND c.industry=?
           ORDER BY other_keys DESC,seen_again DESC,c.parents DESC,c.supplier LIMIT ?""",
        [*binding, limit],
    )
    clues = results(
        db,
        """WITH direct AS (
           SELECT material,count(DISTINCT award) AS prime_mentions FROM mentions
           WHERE psc=? AND industry=? GROUP BY material
        ), lower_tier AS (
           SELECT material,count(DISTINCT (award,sub_no)) AS sub_mentions
           FROM sub_mentions JOIN sub_paths USING(award,sub_no,supplier)
           WHERE psc=? AND industry=? GROUP BY material
        ), historical AS (SELECT DISTINCT material,true AS old_use FROM uses WHERE industry=?)
        SELECT material,coalesce(prime_mentions,0) AS prime_mentions,
           coalesce(sub_mentions,0) AS sub_mentions,coalesce(old_use,false) AS historical_use
        FROM direct FULL OUTER JOIN lower_tier USING(material)
          FULL OUTER JOIN historical USING(material)
        ORDER BY sub_mentions DESC,prime_mentions DESC,material""",
        [*binding, *binding, binding[1]],
    )
    qualify = results(db, "SELECT * FROM referrals WHERE psc=? AND industry=?", binding)
    return {
        "review": selected,
        "qualification_checks": reasons(qualify[0]) if qualify else [],
        "in_comparison": bool(rows),
        "checks": [r["next_check"] for r in checks],
        "agreements": traces,
        "common_subrecipients": common,
        "material_clues": clues,
        "limit": "Classification and text are leads. Confirm the specification and production.",
    }
