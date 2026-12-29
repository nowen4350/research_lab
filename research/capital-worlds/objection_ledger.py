"""Reconstruct counts and amounts at each observational unit, before allocating supply."""

from collections import Counter, defaultdict
from datetime import date
from math import fsum

from objection_archive import SELLERS, SLAB_CODES
from objection_forms import CSI, same_amount
from objection_inputs import OLD_END, seller_name


def amount(seq):
    """All monetary-looking quantities here and below are kilograms."""
    return round(fsum(v for v in seq if v is not None), 3)


def count(rows):
    rows = list(rows)
    return {
        "n": len(rows),
        "missing_kg": sum(r.kg is None for r in rows),
        "zero": sum(r.kg == 0 for r in rows),
        "kg": amount(r.kg for r in rows),
    }


def groups(items, by):
    out = defaultdict(list)
    for r in items:
        out[by(r)].append(r)
    return out


def tally(pairs):
    pairs = list(pairs)
    return {
        "repeated_request": count(r for r, c in pairs),
        "copied": count(c for r, c in pairs),
        "once": count({r.doc: r for r, c in pairs}.values()),
        "seller_request": count({(r.doc, c.seller): r for r, c in pairs}.values()),
        "buyers": len({r.buyer for r, c in pairs}),
        "sellers": len({c.seller for r, c in pairs}),
        "code_agrees": sum(bool(r.code) and r.code == c.code for r, c in pairs),
        "amount_agrees": sum(same_amount(r.kg, c.kg) for r, c in pairs),
    }


def envelope(rows, by):
    """Stress entire strata as purchase alternatives. Never assert equivalence."""
    counts = groups(rows, by)
    return count(max(rs, key=lambda r: r.kg or 0) for rs in counts.values())


def disposition(flags):
    for status in (
        "approved",
        "denied_production",
        "denied_incomplete",
        "denied_country",
        "pending",
    ):
        if status in flags:
            return status
    if "denied" in flags:
        return "denied_untyped"
    return "missing"


def menu(book, reqs):
    reqs = list(reqs)
    statuses = groups(reqs, lambda r: disposition(book.flags[r.doc]))
    return {
        "total": count(reqs),
        "outcomes": {k: count(rs) for k, rs in statuses.items()},
        "100pct_unavailable": count(r for r in reqs if r.unavailable == 1),
        "reported_unavailability": sum(r.unavailable is not None for r in reqs),
        "valid_code": sum(bool(r.code) for r in reqs),
    }


def bridge(book, pairs):
    out = tally(pairs)
    unique = {r.doc: r for r, c in pairs}
    yes = {r.doc: r for r, c in pairs if c.current == "YES"}
    out.update(
        any_current=menu(book, yes.values()),
        no_current=count(r for i, r in unique.items() if i not in yes),
        both=count(r for r in yes.values() if r.unavailable == 1),
        dispositions=menu(book, unique.values()),
        by_response={
            k or "unknown": count(c for r, c in pairs if c.current == k) for k in ("YES", "NO", "")
        },
        same_filing=envelope(
            unique.values(), lambda r: (r.buyer, r.code, r.kg, r.origins, r.received)
        ),
        same_day=envelope(unique.values(), lambda r: (r.buyer, r.code, r.day)),
        buyer_code=envelope(unique.values(), lambda r: (r.buyer, r.code)),
        max_links=max(Counter(r.doc for r, c in pairs).values()),
    )
    return out


def china(rows):
    """Bound exposure under truthful total and origin labels only."""
    listed = [r for r in rows if r.china]
    reliable = [
        r
        for r in listed
        if same_amount(r.kg, sum(q or 0 for origin, q in r.portions))
        and all(origin in r.origins for origin, q in r.portions if q)
    ]
    return {
        "listed": count(listed),
        "sole": count(r for r in listed if r.sole_china),
        "balanced": count(reliable),
        "balanced_china_kg": amount(
            q for r in reliable for origin, q in r.portions if origin == "CHINA"
        ),
        "listed_raw_parts_kg": amount(
            q for r in listed for origin, q in r.portions if origin == "CHINA"
        ),
    }


def original(path):
    import openpyxl

    w = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        records = list(w.worksheets[0].values)
    finally:
        w.close()
    names = {row[0]: row[1:4] for row in records[2:-2]}
    if len(names) != 66 or records[-2][0] != "Total":
        raise ValueError("Unexpected headline table")
    totals = tuple(amount(col) for col in zip(*names.values(), strict=True))
    if totals != tuple(round(x, 3) for x in records[-2][1:4]):
        raise ValueError("Headline table arithmetic")
    return names, totals


def crosswalk(names, pairs):
    """Six conspicuous naming changes, used only to measure missing support."""
    aliases = {
        "Michigan Seamless Tube, LLC (MST)": "Michigan Seamless Tube, LLC",
        "BENTELER Steel/Tube Manufacturing Corp.": "BENTELER Steel/Tube Manufacturing Corporation",
        "Plymouth Tube Co.": "Plymouth Tube Company",
        "Phoenix Tube Co. , Inc.": "Phoenix Tube Company, Inc.",
        "Evraz Inc. NA": "EVRAZ North America, Inc.",
        "Berg Steel Pipe Corp.": "Berg Steel Pipe Corporation",
    }
    freq = Counter(c.seller for r, c in pairs)
    report = {}
    for variant in ("literal", "aliases"):
        cited = Counter()
        for key, v in names.items():
            cited[seller_name(aliases.get(key, key) if variant == "aliases" else key)] += v[0]
        report[variant] = {
            "in_common": len(freq.keys() & cited.keys()),
            "insufficient": sum(bool(n) for n in (cited - freq).values()),
            "missing_links": sum((cited - freq).values()),
            "additional_links": sum((freq - cited).values()),
        }
    return report


def ledger(book, table):
    original_rows, totals = original(table)
    pairs = list(book.pairs())
    unique = {r.doc: r for r, c in pairs}
    pre = [r for r in book.requests.values() if r.day <= OLD_END]
    nov = bridge(book, pairs)
    by_seller = {}
    for s in SELLERS:
        named = [(r, c) for r, c in pairs if c.seller == s]
        by_seller[s] = {
            "table": list(original_rows[s]),
            "cohort": bridge(book, named),
            "slab": tally((r, c) for r, c in named if r.code in SLAB_CODES),
            "csi": tally((r, c) for r, c in named if r.buyer == CSI),
            "other": tally((r, c) for r, c in named if r.code not in SLAB_CODES),
        }
    china_pairs = [(r, c) for r, c in pairs if r.china]
    slabs = [(r, c) for r, c in pairs if r.code in SLAB_CODES]
    all_2018 = list(book.pairs(date(2018, 12, 31)))
    by_id = sorted(all_2018, key=lambda p: p[1].doc)[: int(totals[0])]
    return {
        "headline": {
            "firms": len(original_rows),
            "links": int(totals[0]),
            "repeated_kg": totals[1],
            "objection_kg": totals[2],
            "reconciliation": crosswalk(original_rows, pairs),
        },
        "by_id_diagnostic": {
            "ledger": tally(by_id),
            "after_cutoff": sum(r.day > OLD_END for r, c in by_id),
            "last_request_day": max(r.day for r, c in by_id).isoformat(),
        },
        "development": {
            "sheets": dict(book.audit),
            "links": tally(all_2018),
            "requests": len(book.flags),
        },
        "menu_to_nov1": menu(book, pre),
        "unopposed": menu(book, [r for r in pre if r.doc not in unique]),
        "request_day_through_nov1": nov,
        "through_oct1": tally(book.pairs(date(2018, 10, 1))),
        "by_seller": by_seller,
        "origin_accounting": china(unique.values()),
        "china_listed": bridge(book, china_pairs),
        "china_sole": bridge(book, [(r, c) for r, c in china_pairs if r.sole_china]),
        "slab_codes": bridge(book, slabs),
        "slab_china": count(r for r in unique.values() if r.china and r.code in SLAB_CODES),
        "ex_slab": bridge(book, [(r, c) for r, c in pairs if r.code not in SLAB_CODES]),
        "csi": bridge(book, [(r, c) for r, c in pairs if r.buyer == CSI]),
        "slab_buyers": {
            b: count(rs)
            for b, rs in groups(
                (r for r in unique.values() if r.code in SLAB_CODES), lambda r: r.buyer
            ).items()
        },
    }
