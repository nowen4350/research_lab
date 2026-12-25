"""Replay offers from four archived years, keeping procurement identifiers private."""

from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction
from itertools import accumulate
from pathlib import Path

import duckdb
from firms import build as industry
from firms import by_prior
from treasury_inputs import file_digest, ingest, results, single
from vintages import AUGUST

from data.evidence import read

FIELDS = """
  contract_award_unique_key AS award, contract_transaction_unique_key AS action_id,
  action_date::DATE AS action_day, federal_action_obligation::DECIMAL(24,2) AS amount,
  recipient_uei AS recipient, product_or_service_code AS psc, recipient_parent_uei AS parent_id,
  contracting_officers_determination_of_business_size_code AS size_class,
  country_of_product_or_service_origin_code AS origin, recipient_country_code AS office_country,
  number_of_offers_received AS offers, extent_competed_code AS competed,
  award_type_code AS form, naics_code AS industry,
  trim(award_id_piid) AS piid, trim(parent_award_id_piid) AS vehicle_id,
  parent_award_agency_id AS vehicle_agency,
  parent_award_single_or_multiple_code AS vehicle_kind,
  parent_award_single_or_multiple AS vehicle_label, award_or_idv_flag AS level_name
"""


def load(db, root, year):
    if year in AUGUST:
        count, expected = AUGUST[year]
        path = root / f"FY{year}_097_Contracts_Full_20260806.zip"
    else:
        record = read(Path(__file__).with_name("earlier.json"))[str(year)]
        count, expected = record["rows"], record["sha256"]
        path = root / f"FY{year}_097_Contracts_Full_20261206.zip"
    if file_digest(path) != expected:
        raise ValueError(f"Changed procurement archive in FY{year}")
    ram = Path("/dev/shm")
    ingest(
        db,
        path,
        "annual",
        FIELDS,
        count,
        f"awarding_agency_code='097' AND action_date_fiscal_year='{year}'",
        scratch=ram if ram.is_dir() else None,
    )
    return count


def cohort(db, year, pairs=False):
    # A non-null key is required before grouping on product and award.
    db.execute(
        """
        CREATE TEMP TABLE scoped AS
        SELECT trim(award) AS id, action_id,
            CASE WHEN ? THEN concat(trim(psc),'-',trim(industry)) ELSE trim(psc) END AS code,
            trim(recipient) AS u,
            CASE WHEN regexp_full_match(trim(parent_id),'[A-Z0-9]{12}')
                 THEN trim(parent_id) END AS parent_id,
            CASE WHEN regexp_full_match(trim(offers),'[+]?[0-9]+([.]0+)?')
                 AND try_cast(trim(offers) AS BIGINT) > 0
                 THEN try_cast(trim(offers) AS BIGINT) END AS bids,
            size_class, origin, office_country, competed, form,
            CASE WHEN vehicle_id<>'' THEN vehicle_id || '_' || coalesce(vehicle_agency,'')
                END AS linked,
            coalesce(vehicle_id<>'' AND vehicle_kind='S'
                AND vehicle_label='SINGLE AWARD',false) AS single_vehicle,
            coalesce(vehicle_id<>'' AND vehicle_kind='M'
                AND vehicle_label='MULTIPLE AWARD',false) AS multi_vehicle
        FROM annual WHERE action_day >= make_date(?-1,10,1) AND action_day < make_date(?,4,1)
            AND amount>0 AND regexp_full_match(trim(psc),'[0-9]{4}') AND trim(award)<>''
            AND (NOT ? OR regexp_full_match(trim(industry),'[0-9]{6}'))
        """,
        [pairs, year, year, pairs],
    )
    db.execute(
        """
        CREATE TEMP TABLE per_award AS
        SELECT id, code, count(*) AS actions,
            CASE WHEN count(u)=count(*) AND min(u)=max(u)
                AND regexp_full_match(min(u),'[A-Z0-9]{12}') THEN min(u) END AS supplier,
            CASE WHEN count(parent_id)=count(*) AND min(parent_id)=max(parent_id)
                THEN min(parent_id) END AS owner,
            CASE WHEN count(bids)=count(*) AND min(bids)=max(bids) THEN min(bids) END AS n,
            CASE WHEN count(size_class)=count(*) AND min(size_class)=max(size_class)
                THEN min(size_class) END AS business,
            CASE WHEN count(origin)=count(*) AND min(origin)=max(origin)
                THEN min(origin) END AS made,
            CASE WHEN count(office_country)=count(*) AND min(office_country)=max(office_country)
                THEN min(office_country) END AS office,
            CASE WHEN count(competed)=count(*) AND min(competed)=max(competed)
                THEN min(competed) END AS competition,
            CASE WHEN count(form)=count(*) AND min(form)=max(form) THEN min(form) END AS form,
            count(linked)=0 AS none_linked,
            bool_and(single_vehicle) AS sole, bool_and(multi_vehicle) AS many,
            CASE WHEN count(linked)=count(*) AND min(linked)=max(linked)
                THEN min(linked) END AS vehicle
        FROM scoped GROUP BY id,code
        """
    )
    scope = single(
        db,
        """
        SELECT sum(actions) AS actions, count(*) AS awards,
            countif(supplier IS NULL) AS ambiguous, count(DISTINCT id) AS keys,
            countif(supplier IS NOT NULL AND n IS NOT NULL) AS offers
        FROM per_award
    """,
    )
    if (
        not scope["actions"]
        or scope["actions"]
        != db.execute("SELECT count(DISTINCT action_id) FROM scoped").fetchone()[0]
    ):
        raise ValueError("Check action coverage")
    name = "finer" if pairs else "broad"
    db.execute(
        f"CREATE TEMP TABLE {name}{year} AS SELECT * FROM per_award WHERE supplier IS NOT NULL"
    )
    if pairs and year in (2023, 2025):
        db.execute(f"""
          CREATE TEMP TABLE prior_vehicles AS
          SELECT DISTINCT linked AS vehicle FROM scoped
          SEMI JOIN {name}{year} USING(id,code) WHERE linked IS NOT NULL
        """)
    db.execute("DROP TABLE per_award; DROP TABLE scoped")
    return scope


def compare_tables(db, name, dates=(2025, 2026)):
    """One observation per earlier unit, with later fiscal-year follow-up."""
    if name not in ("finer", "broad"):
        raise ValueError("Unknown product partition")
    for role, year in zip(("previous_awards", "next_awards"), dates, strict=True):
        db.execute(f"CREATE OR REPLACE TEMP VIEW {role} AS SELECT * FROM {name}{int(year)}")
    return results(
        db,
        """
        WITH first AS (
            SELECT code, count(*) AS prior, count(DISTINCT supplier) AS sellers,
                count(DISTINCT coalesce(owner,supplier)) AS owners,
                countif(owner IS NULL) AS no_parent, countif(business='S') AS small,
                countif(business IS NULL OR business NOT IN ('O','S')) AS unknown_size,
                count(n) AS old_offers, countif(n=1) AS old_one,
                countif(made NOT IN ('US','USA')) AS foreign_origin,
                countif(made IS NULL) AS blank_origin,
                countif(office IN ('US','USA') AND made NOT IN ('US','USA')) AS via_us
            FROM previous_awards GROUP BY code
        ), later AS (
            SELECT b.code,count(*) AS later, count(b.n) AS observed, countif(b.n=1) AS one,
                countif(b.business='S') AS later_small,
                countif(b.office IN ('US','USA') AND b.made NOT IN ('US','USA')) AS later_via,
                count(DISTINCT b.supplier) AS later_sellers,
                count(DISTINCT coalesce(b.owner,b.supplier)) AS later_owners,
                countif(f.id IS NULL) AS new_keys,
                count(DISTINCT b.supplier) FILTER (WHERE f.id IS NULL) AS recipients_new_keys,
                countif(p.supplier IS NULL) AS awards_new_supplier,
                count(DISTINCT b.supplier) FILTER (WHERE p.supplier IS NULL) AS new_sellers,
                countif(b.owner IS NULL) AS no_later_parent,
                countif(b.n IS NOT NULL AND f.id IS NULL) AS fresh,
                countif(b.n=1 AND f.id IS NULL) AS fresh_one,
                countif(b.n IS NOT NULL AND b.form IN ('B','D')) AS standalone,
                countif(b.n=1 AND b.form IN ('B','D')) AS standalone_one
            FROM next_awards b
            LEFT JOIN (SELECT DISTINCT code,supplier FROM previous_awards) p
                ON b.code=p.code AND b.supplier=p.supplier
            LEFT JOIN (SELECT DISTINCT id FROM previous_awards) f ON b.id=f.id
            GROUP BY b.code
        )
        SELECT * FROM first LEFT JOIN later USING(code) ORDER BY code
    """,
    )


def supplier_cells(db):
    """All product–industry pairs with at least ten awards in period one.
    Include same-recipient checks on the same units, no public identifiers.
    """
    for name in ("previous_awards", "next_awards"):
        db.execute(f"""
            CREATE OR REPLACE TEMP VIEW seller_{name} AS
            WITH firm AS (
                SELECT code,supplier,count(*) AS wins,
                  countif(office IN ('USA','US') AND made NOT IN
                    ('USA','US','UMI','PRI','VIR','ASM','MNP','GUM')) AS via,
                  countif(business='S') AS classified,
                  count(n) AS offers, coalesce(countif(n=1),0) AS sole
                FROM {name}
                GROUP BY code,supplier
            )
            SELECT *, count(*) OVER (PARTITION BY code) AS winners
            FROM firm
        """)
    return single(
        db,
        """
        WITH early AS (
           SELECT *, 2*via>wins AS imported, 2*classified>wins AS small,
                  offers>=5 AND 2*sole>offers AS thin
           FROM seller_previous_awards
           WHERE wins>=10 AND winners<=3
        )
        SELECT count(*) AS cells, count(DISTINCT a.code) AS pairs,
            countif(a.small) AS small, countif(a.via>0) AS any,
            countif(a.imported) AS majority,
            countif(a.via=a.wins) AS every,
            countif(a.imported AND a.small) AS small_majority,
            countif(a.imported AND a.small AND a.thin) AS same_supplier,
            countif(a.small AND a.via>0 AND a.thin) AS loose,
            countif(a.small AND a.via>0 AND b.via>0 AND 2*b.classified>b.wins AND b.wins>=10
                AND b.winners<=3) AS again_small_any,
            countif(a.imported AND a.small AND b.wins>=10 AND b.winners<=3
                AND 2*b.classified>b.wins AND 2*b.via>b.wins) AS again_small_majority
        FROM early a LEFT JOIN seller_next_awards b USING(code,supplier)
    """,
    )


def new_arrangements(db, threshold):
    codes = results(
        db,
        """
      WITH p AS (
        SELECT code,count(*) AS prior,count(DISTINCT supplier) AS sellers
        FROM previous_awards GROUP BY code
      ), v AS (
        SELECT code, count(*) AS later, countif(fresh) AS new_keys,
           countif(fresh AND clean) AS consistent,
           countif(fresh AND clean AND unseen) AS beyond,
           count(DISTINCT if(vehicle IS NULL,'award:' || id,'idv:' || vehicle))
              FILTER(WHERE fresh AND clean AND unseen) AS distinct_cases,
           count(DISTINCT supplier) FILTER(WHERE fresh AND clean AND unseen) AS recipients
        FROM remaining GROUP BY code
      )
      SELECT * FROM p LEFT JOIN v USING(code) WHERE prior>=10 ORDER BY code
    """,
    )
    hit = [
        {**r, "later": 1, "yes": int(0 < r["recipients"] <= 3)}
        for r in codes
        if (r["distinct_cases"] or 0) >= threshold
    ]
    score, bins, pairs = contrast(hit, measure="later", number="yes", threshold=1)
    score.pop("bounds", None)

    def support(few):
        some = [r for r in codes if (r["sellers"] <= 3) == few]
        stages = ["later", "new_keys", "consistent", "beyond", "distinct_cases"]
        retained = [r for r in pairs if (r["sellers"] <= 3) == few]
        return {
            "prior": len(some),
            "at_least": [sum((r[k] or 0) >= threshold for r in some) for k in stages],
            "qualified": len(retained),
            "hits": sum(r["yes"] for r in retained),
        }

    return {
        "threshold": threshold,
        "few": support(True),
        "many": support(False),
        "bins": bins,
        "score": score,
    }


def weights_summary(links, weights):
    """Vary an unknown offer status together across orders on one parent."""
    k = links["arrangements"] - links["found"]
    if (
        min(weights, default=1) <= 0
        or len(weights) != k
        or sum(weights) != links["orders"] - links["observed"]
    ):
        raise ValueError("Incomplete parent mapping")
    unresolved = links["orders"] - links["observed"]
    units = links["arrangements"] // 2 + 1 - links["single_offer_parents"]
    load = links["orders"] // 2 + 1 - links["one"]
    if not 0 < units <= k or not 0 < load <= unresolved:
        return {
            "unresolved": k,
            "unknown_weight": unresolved,
            "need_ids": units,
            "need_orders": load,
            "ambiguous": False,
        }
    vals = sorted(weights)
    low = list(accumulate(vals, initial=0))
    high = list(accumulate(reversed(vals), initial=0))
    small = bisect_left(high, load)
    large = bisect_left(low, load)
    return {
        "unresolved": k,
        "unknown_weight": unresolved,
        "need_ids": units,
        "need_orders": load,
        "ambiguous": True,
        "possible_by_weight": small,
        "necessary_by_weight": large,
        "upper_at_crossing": [high[small - 1], high[small]],
        "lower_at_crossing": [low[large - 1], low[large]],
        "at_parent_majority": [low[units], high[units]],
        "just_before": [low[units - 1], high[units - 1]],
    }


def renewal(db):
    db.execute("""
       CREATE OR REPLACE TEMP VIEW remaining AS
       WITH known_ids AS (SELECT DISTINCT id FROM previous_awards)
       SELECT r.code,r.id,r.supplier,r.vehicle,
         r.none_linked OR r.vehicle IS NOT NULL AS clean,
         i.id IS NULL AS fresh, p.vehicle IS NULL AS unseen
       FROM next_awards r
       LEFT JOIN known_ids i USING(id)
       LEFT JOIN prior_vehicles p USING(vehicle)
    """)
    # An associated IDV transaction may be a retroactive correction. Only seek
    # corroboration, never use this as a feature for predicting later activity.
    db.execute("""
      CREATE OR REPLACE TEMP VIEW links AS
      WITH consistent AS (
          SELECT award, CASE WHEN count(*)=count(n) AND min(n)=max(n) THEN min(n) END AS offers
          FROM idvs GROUP BY award
      )
      SELECT r.vehicle,t.award,t.offers FROM next_awards r LEFT JOIN consistent t
        ON t.award='CONT_IDV_' || r.vehicle
      WHERE r.sole AND r.n IS NULL
    """)
    evidence = single(
        db,
        """
      SELECT count(*) AS orders,count(vehicle) AS linked,count(award) AS present,
             count(offers) AS observed,countif(offers=1) AS one,countif(offers>1) AS several,
             count(DISTINCT vehicle) AS arrangements,count(DISTINCT award) AS found,
             count(DISTINCT award) FILTER(WHERE offers=1) AS single_offer_parents,
             count(DISTINCT award) FILTER(WHERE offers>1) AS multi_offer_parents
      FROM links
    """,
    )
    weights = [
        r["n"]
        for r in results(
            db,
            """
      SELECT vehicle,count(*) AS n FROM links WHERE offers IS NULL GROUP BY vehicle
    """,
        )
    ]
    return {
        "weights": weights_summary(evidence, weights),
        "primary": new_arrangements(db, 10),
        "sensitivity": new_arrangements(db, 5),
        "parent_lookup": evidence,
    }


def vehicles(db):
    """Flag only positive evidence. Treat missing links as unknown in the count table."""
    rows = results(
        db,
        """
      SELECT n IS NOT NULL AS observed, count(*) AS records, countif(sole) AS single,
        countif(many) AS multiple, countif(vehicle IS NULL) AS unlinked,
        countif(NOT sole AND NOT many) AS other,
        countif(sole AND n=1) AS one_on_single,
        countif(sole AND n>1) AS several_on_single
      FROM next_awards GROUP BY observed ORDER BY observed
    """,
    )
    by_observed = {r.pop("observed"): r for r in rows}
    missing = by_observed[False]
    if not by_observed[True]["records"]:
        raise ValueError("No observed offers")
    decision = (
        "open"
        if missing["records"] < 100
        else "pass"
        if missing["single"] * 2 > missing["records"]
        else "fail"
    )
    # Collapse a known parent once in each pair. Keep unlinked awards as themselves.
    codes = results(
        db,
        """
      WITH early AS (
        SELECT code, count(*) AS prior, count(DISTINCT supplier) AS sellers
        FROM previous_awards GROUP BY code
      ), orders AS (
        SELECT code, count(*) AS later, countif(sole) AS yes,
            count(n) AS reported, countif(sole AND n IS NOT NULL) AS documented
        FROM next_awards GROUP BY code
      ), units AS (
        SELECT code, count(*) AS grouped, countif(unanimous) AS all_single
        FROM (
            SELECT code,bool_and(sole) AS unanimous
            FROM next_awards GROUP BY code,vehicle,
                CASE WHEN vehicle IS NULL THEN id END
        ) GROUP BY code
      )
      SELECT * FROM early JOIN orders USING(code) JOIN units USING(code) ORDER BY code
    """,
    )
    primary, bins, _ = contrast(codes, measure="later", number="yes")
    primary.pop("bounds", None)
    observed = contrast(
        [{**r, "later": r["reported"]} for r in codes], measure="reported", number="documented"
    )[0]
    observed.pop("bounds", None)
    distinct = contrast(
        [{**r, "later": r["grouped"]} for r in codes], measure="grouped", number="all_single"
    )[0]
    distinct.pop("bounds", None)
    return {
        "unknown": missing,
        "observed": by_observed[True],
        "majority": decision,
        "difference": primary,
        "bins": bins,
        "observed_only": observed,
        "collapse_vehicles": distinct,
    }


def filing_case(db):
    """The public IDIQ in exhibit 10.1 of the September 2025 10-Q. All months."""
    return results(
        db,
        """
        SELECT piid='SP800025D0007' AS is_parent, count(*) AS actions,
          count(DISTINCT piid) AS distinct_awards,
          countif(size_class='S') AS small,
          countif(office_country='USA') AS us_recipient,
          countif(coalesce(origin='USA',false)) AS us_origin,
          countif(offers IS NULL) AS no_offer_data, countif(coalesce(offers='1',false)) AS one,
          countif(coalesce(vehicle_kind='S',false)) AS single,
          countif(amount>0) AS positive, countif(amount>0 AND action_day<make_date(
                year(action_day)+if(month(action_day)>=10,1,0),4,1)) AS first_half_positive
        FROM annual WHERE piid='SP800025D0007' OR vehicle_id='SP800025D0007'
        GROUP BY is_parent ORDER BY is_parent
    """,
    )


def analyze(db, scope, dates, benchmark):
    output = {}
    for key, counts in scope.items():
        rows = compare_tables(db, key, dates)
        output[key] = summary(counts, rows)
        if key == "finer":
            output[key]["supplier_cells"] = supplier_cells(db)
            output["firms"] = industry(benchmark, rows)
            output["channel"] = vehicles(db)
            output["renewal"] = renewal(db)
    return output


def build(root, earlier=False):
    with duckdb.connect(config={"threads": 4, "memory_limit": "7GB"}) as db:
        scope = {"finer": {}} if earlier else {"broad": {}, "finer": {}}
        dates = (2023, 2024) if earlier else (2025, 2026)
        case = {}
        db.execute("CREATE TEMP TABLE idvs(award VARCHAR,n BIGINT)")
        for year in dates:
            count = load(db, root, year)
            disagree = single(
                db,
                """
                SELECT count(*) AS k FROM annual WHERE
                  (vehicle_kind='S') IS DISTINCT FROM (vehicle_label='SINGLE AWARD')
                  OR (vehicle_kind='M') IS DISTINCT FROM (vehicle_label='MULTIPLE AWARD')
            """,
            )
            if disagree["k"]:
                raise ValueError("Check Treasury vehicle flags")
            db.execute("""
              INSERT INTO idvs SELECT trim(award),
                CASE WHEN regexp_full_match(trim(offers),'[+]?[0-9]+([.]0+)?')
                      AND try_cast(trim(offers) AS BIGINT)>0
                     THEN try_cast(trim(offers) AS BIGINT) END
              FROM annual WHERE level_name='IDV' AND trim(award)<>''
            """)
            if not earlier:
                case[str(year)] = filing_case(db)
            for name in scope:
                scope[name][str(year)] = {**cohort(db, year, name == "finer"), "archive": count}
            db.execute("DROP TABLE annual")
        result = analyze(db, scope, dates, root)
        if case:
            result["channel"]["filing"] = case
        return result


def estimates(rows, denominator, numerator):
    """Unknown outcomes vary independently within the fixed comparison sample."""
    one = sum((Fraction(r[numerator], r[denominator]) for r in rows), Fraction()) / len(rows)
    lo = sum((Fraction(r[numerator], r["later"]) for r in rows), Fraction()) / len(rows)
    hi = lo + sum(
        (Fraction(r["later"] - r[denominator], r["later"]) for r in rows), Fraction()
    ) / len(rows)
    return one, lo, hi


def contrast(
    codes, sellers="sellers", k=3, measure="observed", number="one", split=False, threshold=5
):
    eligible = [r for r in codes if r["prior"] >= 10 and (r[measure] or 0) >= threshold]
    strata = defaultdict(lambda: [[], []])
    for r in eligible:
        key = str(by_prior(r["prior"]))
        if split:
            if r["old_offers"] < 5:
                continue
            key += "-" + str(min(3, 4 * r["old_one"] // r["old_offers"]))
        strata[key][int(r[sellers] > k)].append(r)
    volume = [0, 0]
    masses = [Fraction()] * 4
    bins = []
    retained = []
    for label, (few, many) in sorted(strata.items()):
        row = {"bin": label, "few": len(few), "many": len(many)}
        bins.append(row)
        if not few or not many:
            continue
        retained.extend(few + many)
        a, low, high = estimates(few, measure, number)
        b, x, y = estimates(many, measure, number)
        volume[0] += len(few)
        volume[1] += len(many)
        for i, v in enumerate([a, b, low - y, high - x]):
            masses[i] += v * len(few)
        row.update(few_rate=round(float(a), 7), many_rate=round(float(b), 7))
    label = "open" if min(volume) < 10 else "pass" if masses[0] > masses[1] else "fail"
    report = {"decision": label, "eligible": len(eligible), "retained": volume}
    if volume[0]:
        a, b, lo, hi = [x / volume[0] for x in masses]
        report.update(
            few=round(float(a), 9),
            many=round(float(b), 9),
            difference=round(float(a - b), 9),
            bounds=[round(float(x), 9) for x in (lo, hi)],
        )
    return report, bins, retained


def warnings(row, later=False):
    keys = (
        ("later", "later_sellers", "later_small", "later_via", "observed", "one")
        if later
        else ("prior", "sellers", "small", "via_us", "old_offers", "old_one")
    )
    awards, sellers, small, via, known, one = (row[k] or 0 for k in keys)
    return (
        awards >= 10
        and 0 < sellers <= 3
        and 2 * small > awards
        and via > 0
        and known >= 5
        and 2 * one > known
    )


def describe(rows):
    return {
        "codes": len(rows),
        "awards": sum(r["prior"] for r in rows),
        "small": sum(r["small"] for r in rows),
        "small_majority_codes": sum(2 * r["small"] > r["prior"] for r in rows),
        "unknown_size": sum(r["unknown_size"] for r in rows),
        "any_import_code": sum(r["foreign_origin"] > 0 for r in rows),
        "foreign_origin": sum(r["foreign_origin"] for r in rows),
        "via_us": sum(r["via_us"] for r in rows),
        "blank_origin": sum(r["blank_origin"] for r in rows),
        "no_parent": sum(r["no_parent"] for r in rows),
        "all_four_proxies": sum(warnings(r) for r in rows),
        "both_periods": sum(warnings(r) and warnings(r, True) for r in rows),
        "latest_observed": sum(bool(r["later"]) for r in rows),
        "few_again": sum(0 < (r["later_sellers"] or 0) <= 3 for r in rows),
        "a_new_recipient": sum(bool(r["new_sellers"]) for r in rows),
        "new_keys": sum(r["new_keys"] or 0 for r in rows),
        "awards_new_supplier": sum(r["awards_new_supplier"] or 0 for r in rows),
        "later_awards": sum(r["later"] or 0 for r in rows),
        "later_offers": sum(r["observed"] or 0 for r in rows),
        "later_one": sum(r["one"] or 0 for r in rows),
    }


def persistence(codes):
    # For this endpoint every qualifying later pair has one fully observed outcome.
    outcomes = [
        {**r, "later": 1, "yes": int(r["later_sellers"] <= 3)}
        for r in codes
        if (r["later"] or 0) >= 10
    ]
    effect, bins, retained = contrast(outcomes, measure="later", number="yes", threshold=1)
    effect["counts"] = [
        sum(r["yes"] for r in retained if (r["sellers"] <= 3) == arm) for arm in (True, False)
    ]
    effect.pop("bounds", None)
    return {"result": effect, "bins": bins}


def summary(scope, codes):
    earlier = set(scope) == {"2023", "2024"}
    if not codes or not (earlier or set(scope) == {"2025", "2026"}):
        raise ValueError("Missing code cohort")
    primary, bins, retained = contrast(codes)
    if earlier and primary["decision"] != "open":
        primary["decision"] = "pass" if primary["decision"] == "fail" else "fail"
    prior = [r for r in codes if r["prior"] >= 10]
    broad = [r for r in codes if r["prior"] >= 1]
    arms = {
        "all": broad,
        "prior_10": prior,
        "few": [r for r in prior if r["sellers"] <= 3],
        "stable_few": [
            r
            for r in prior
            if (r["later"] or 0) >= 10 and r["sellers"] <= 3 and r["later_sellers"] <= 3
        ],
        "single": [r for r in prior if r["sellers"] == 1],
        "flagged": [r for r in prior if warnings(r)],
        "few_retained": [r for r in retained if r["sellers"] <= 3],
        "many_retained": [r for r in retained if r["sellers"] > 3],
    }
    other = {
        "parents": contrast(codes, "owners")[0],
        "only_one": contrast(codes, k=1)[0],
        "up_to_five": contrast(codes, k=5)[0],
        "new_keys": contrast(codes, measure="fresh", number="fresh_one")[0],
        "standalone": contrast(codes, measure="standalone", number="standalone_one")[0],
        "past_quartile": contrast(codes, split=True)[0],
    }
    new = [{**r, "later": r["new_keys"], "later_sellers": r["recipients_new_keys"]} for r in codes]
    parents = [{**r, "sellers": r["owners"], "later_sellers": r["later_owners"]} for r in codes]
    return {
        "persistent_new_keys": persistence(new)["result"],
        "persistent_parents": persistence(parents)["result"],
        "inputs": scope,
        "primary": primary,
        "bins": bins,
        "diagnostics": other,
        "persistence": persistence(codes),
        "groups": {k: describe(v) for k, v in arms.items()},
    }
