"""Trace named material forms, without assigning a national origin to a customer."""

import re
from collections import Counter, defaultdict
from functools import cache

from chain_views import HERE, materials, read, results
from flows import form_codes

EXCLUDE = re.compile(
    r"\b(SERVICES?|BUFFER|SUBSCRIPTIONS?|STORAGE|RECYCLING|ROTATION|"
    r"SAMPLING|TESTING|QUALIFICATION|MAINTENANCE|RESEARCH)\b"
)


@cache
def rules():
    forms = form_codes()
    ledger = materials()
    lookup = {}
    for key, pattern, name, scope, codes in read(HERE / "matches.json"):
        if (
            name not in ledger
            or key in lookup
            or any(forms[c] != name for c in codes)
            or (scope == "unmapped") != (not codes)
            or scope not in {"same form", "possible forms", "broader", "unmapped"}
        ):
            raise ValueError(f"Check reviewed map {key}")
        lookup[key] = (re.compile(r"\b" + pattern + r"\b"), name, scope, codes)
    return lookup


def classify(description):
    text = (description or "").upper()
    if EXCLUDE.search(text):
        return "service or other scope"
    matches = [k for k, (pattern, *_) in rules().items() if pattern.search(text)]
    return matches[0] if len(matches) == 1 else "review separately"


def selection(db):
    # Purposefully restricted to numeric product codes in one public stockpile office.
    records = results(
        db,
        """SELECT action_id, award, modification, uei,owner, signed_day,
             psc,industry,form,origin,size_class,vehicle,detail,solicitation,
             offers
        FROM current_actions WHERE obligation>0 AND office='SP8000'
        AND regexp_full_match(psc,'[0-9]{4}') ORDER BY signed_day,action_id""",
    )
    labels = defaultdict(list)
    for r in records:
        labels[classify(r["detail"])].append(r)
    counts = {k: len(v) for k, v in labels.items() if k not in rules()}
    cells = {}
    for k, rows in sorted(labels.items()):
        if k not in rules():
            continue
        _, name, scope, codes = rules()[k]
        cells[k] = {
            "material": name,
            "crosswalk": scope,
            "trade_codes": codes,
            "actions": len(rows),
            "award_keys": len({r["award"] for r in rows}),
            "recipients": len({r["uei"] for r in rows if r["uei"]}),
            "base": sum(r["modification"] == "0" for r in rows),
            "orders": sum(r["vehicle"] is not None for r in rows),
            "separate_base": sum(
                r["modification"] == "0" and r["form"] in {"B", "D"} and r["vehicle"] is None
                for r in rows
            ),
            "small": sum(r["size_class"] == "S" for r in rows),
            "origin_fields": dict(sorted(Counter(r["origin"] or "unknown" for r in rows).items())),
        }
    if (
        sum(counts.values()) + sum(c["actions"] for c in cells.values()) != len(records)
        or not cells
    ):
        raise ValueError("Unreconciled form screen")
    return {"positive_actions": len(records), "outside": counts, "forms": cells}, labels


def commodity_check(db):
    calendar = results(
        db,
        """SELECT period,count(*) AS codes,
           countif(high*2>amount) AS majority,countif(high*10>=9*amount) AS nine_tenths,
           countif(cleared>0 AND largest_cleared*2>cleared) AS majority_cleared
           FROM by_form GROUP BY period ORDER BY period""",
    )
    pairs = results(
        db,
        """SELECT a.code,a.material,a.unit,a.amount AS earlier,
          b.amount AS later,a.leader AS previous,b.leader AS leader,a.high AS previous_top,
          b.high AS top_amount,b.cleared,b.largest_cleared
        FROM by_form a JOIN by_form b USING(code,material,description,unit)
        WHERE a.period='202510' AND b.period='202610' ORDER BY a.code""",
    )
    durable = [
        v
        for v in pairs
        if v["top_amount"] * 2 > v["later"] and v["previous_top"] * 2 > v["earlier"]
    ]
    used = {c for _, _, _, codes in rules().values() for c in codes}
    chosen = [r for r in pairs if r["code"] in used]
    unresolved = sorted(used - {r["code"] for r in chosen})
    if not chosen or unresolved != ["7601106030"]:
        raise ValueError(f"Review missing or revised comparison lines {unresolved}")
    return {
        "calendar": calendar,
        "matched": len(pairs),
        "both_majorities": len(durable),
        "same_leading_country": sum(r["previous"] == r["leader"] for r in durable),
        "covered_forms": {r["code"]: r for r in chosen},
        "outside_paired_lines": unresolved,
    }
