"""Fix a comparison list without exposing the selection rule to the reader."""

from collections import defaultdict

from chain_views import HERE, results, single
from ledger_inputs import read
from offer_models import digest
from review_graph import graph_name, open_graph, verified

BUDGET = 60
FIELDS = ("psc", "industry", "supplier")


def attach_prior(db, root, year):
    db.execute("ATTACH ? AS prior (READ_ONLY)", [str(verified(graph_name(root, year - 1)))])
    return single(db, (HERE / "repeat_reviews.sql").read_text())


def candidates(db):
    # Every firm was shared in the earlier file. A control is still reported in the same
    # market, but no longer shared there, and has no positive selection in another market.
    return results(
        db,
        """WITH visible AS (
            SELECT DISTINCT psc,industry,supplier FROM sub_paths WHERE status='eligible'
        )
        SELECT r.psc,r.industry,r.supplier,coalesce(r.different,false) AS chosen,
               count(DISTINCT e.stable_parent) AS parents,count(*) AS reports
        FROM recurrence r JOIN prior.eligible_paths e USING(psc,industry,supplier)
        SEMI JOIN visible USING(psc,industry,supplier)
        WHERE r.different OR (NOT coalesce(r.same,false) AND r.observed AND
            r.supplier NOT IN (SELECT supplier FROM recurrence WHERE different))
        GROUP BY 1,2,3,4 ORDER BY 1,2,3""",
    )


def matches(rows):
    selected = [r for r in rows if r["chosen"]]
    if not selected or len({identity(r) for r in rows}) != len(rows):
        raise ValueError("Empty or duplicated sample")
    pool = defaultdict(list)
    for r in rows:
        if r["parents"] < 2:
            raise ValueError("Missing earlier parents")
        if not r["chosen"]:
            pool[market(r)].append(r)
    taken = {x["supplier"] for x in selected}
    # First process the markets with few choices, then the less common high counts.
    order = sorted(selected, key=lambda x: (len(pool[market(x)]), -x["parents"], identity(x)))
    pairs = []
    for r in order:
        choices = [q for q in pool[market(r)] if q["supplier"] not in taken]
        if not choices:
            raise ValueError("No distinct visible comparison firm in this market")
        match = min(
            choices,
            key=lambda q: (
                abs(q["parents"] - r["parents"]),
                abs(q["reports"] - r["reports"]),
                identity(q),
            ),
        )
        taken.add(match["supplier"])
        pairs.append((r, match))
    return pairs


def market(row):
    return row["psc"], row["industry"]


def identity(row):
    return row["psc"], row["industry"], row["supplier"]


def plan(db, count):
    pairs = matches(candidates(db))
    if len(pairs) != count:
        raise ValueError("Some recurrent links are missing")
    rows = [r for pair in pairs for r in pair]
    records = defaultdict(list)
    for r in results(
        db,
        """SELECT psc,industry,supplier,stable_parent,prime_uei,award,sub_no,
                  reported_day::VARCHAR AS day FROM prior.eligible_paths
            SEMI JOIN recurrence USING(psc,industry,supplier)
            ORDER BY psc,industry,supplier,stable_parent,award,sub_no""",
    ):
        records[identity(r)].append({k: v for k, v in r.items() if k not in FIELDS})
    sheet, arms = [], {}
    for r in rows:
        key = identity(r)
        case = digest(["FY2025", *key])[:16]
        if len(records[key]) != r["reports"] or case in arms:
            raise ValueError("Ambiguous reader key or incomplete evidence")
        arms[case] = "recurring" if r["chosen"] else "comparison"
        sheet.append(
            {
                "case": case,
                **{k: r[k] for k in FIELDS},
                "earlier_records": records[key],
                "scope": "unknown",
                "alternative": "unknown",
                "minutes": 0,
                "production_evidence": "",
                "delivery_evidence": "",
            }
        )
    sheet.sort(key=lambda x: x["case"])
    summary = {
        "per_arm": len(pairs),
        "minutes_per_case": BUDGET,
        "markets": len({market(r) for r in rows}),
        "equal_parents": sum(a["parents"] == b["parents"] for a, b in pairs),
        "earlier_reports": [sum(r["reports"] for r in group) for group in zip(*pairs, strict=True)],
        "digest": digest([sheet, arms, [[identity(a), identity(b)] for a, b in pairs]]),
    }
    return summary, sheet, arms


def checked_sheet(root):
    with open_graph(root, 2026) as db:
        followup = attach_prior(db, root, 2026)
        expected = read(HERE / "results.json")["2026"]["sample"]
        actual, sheet, arms = plan(db, followup["supplier_links"])
        if expected != actual:
            raise ValueError("Comparison sample changed")
    return sheet, arms


def evaluate_case(row):
    minutes = row["minutes"]
    scope, alternative = row["scope"], row["alternative"]
    if type(minutes) is not int or not 0 <= minutes <= BUDGET:
        raise ValueError("Use whole minutes within the fixed allocation")
    if scope not in ("unknown", "different", "other", "same"):
        raise ValueError("Unrecognized production scope")
    if alternative not in ("unknown", "qualified", "unavailable"):
        raise ValueError("Unrecognized alternative")
    if scope != "same" and alternative != "unknown":
        raise ValueError("First establish a common production step")
    if not all(isinstance(row[k], str) for k in ("production_evidence", "delivery_evidence")):
        raise ValueError("Record evidence locators as text")
    if scope != "unknown" and (not minutes or not row["production_evidence"].strip()):
        raise ValueError("Record dated production evidence")
    if alternative != "unknown" and not row["delivery_evidence"].strip():
        raise ValueError("Record quantity, date and alternative evidence")
    if scope == "unknown" or (scope == "same" and alternative == "unknown"):
        return "unresolved"
    return "confirmed" if alternative == "unavailable" else "ruled_out"


def tally(sheet, arms, returned):
    expected = {r["case"]: r for r in sheet}
    if not expected or set(arms) != set(expected):
        raise ValueError("Check the assignment")
    counts = {
        k: dict(confirmed=0, ruled_out=0, unresolved=0, minutes=0)
        for k in ("recurring", "comparison")
    }
    seen = set()
    for r in returned:
        key = r["case"]
        if key not in expected or key in seen or set(r) != set(expected[key]):
            raise ValueError("Unexpected, repeated or malformed case")
        if any(
            r[k] != expected[key][k] for k in ("psc", "industry", "supplier", "earlier_records")
        ):
            raise ValueError("Changed assignment")
        seen.add(key)
        group = counts[arms[key]]
        group[evaluate_case(r)] += 1
        group["minutes"] += r["minutes"]
    if not any(g["minutes"] for g in counts.values()):
        raise ValueError("No reviews attempted")
    for key in set(expected) - seen:
        counts[arms[key]]["unresolved"] += 1
    yields = []
    for group in counts.values():
        low = group["confirmed"]
        n = low + group["ruled_out"] + group["unresolved"]
        if 2 * n != len(sheet):
            raise ValueError("Use balanced allocations")
        group["assigned"] = n
        group["allocated_minutes"] = n * BUDGET
        yields.append((low, low + group["unresolved"]))
    a, b = yields
    return {
        "groups": counts,
        "extra_confirmed": a[0] - b[0],
        "difference_bounds_in_cases": [a[0] - b[1], a[1] - b[0]],
    }
