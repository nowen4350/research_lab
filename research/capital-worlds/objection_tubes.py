"""Can one steel company be pivotal on a route it just idled?

Old objections identify sites. Portal records give only names. The historical
route is a falsifiable transport assumption, not an unreported 2020 promise.
Compare requests in time and supply each from one plant under extreme calls.
"""

from collections import Counter
from dataclasses import replace
from datetime import date, timedelta
from math import fsum

from objection_archive import SELLERS
from objection_flow import Lot, Rate, summarize
from objection_forms import cells, decode_objection, same_amount
from objection_ledger import groups
from objection_portal import tonnes
from objection_route import RESOLVED, SIZE
from objection_supply import NET

US = SELLERS[1]
LORAIN_T = 380000 * NET
LOST = date(2020, 5, 1)
NATIONAL = "NATIONAL TUBE SUPPLY INC"
DISCOVERY = {"7304390072", "7304390080"}


def site_match(book, folder):
    links = [(r, c) for r, c in book.pairs(date(2018, 12, 31)) if c.seller == US and r.code in SIZE]

    def cities(c):
        return tuple(site.city for site in c.sites[:2] if site.city not in {"", "-999"})

    examples = 0
    for n in (24945, 37302, 37484):
        [(r, c)] = [(r, c) for r, c in links if c.doc == n]
        raw = cells((folder / f"{n}-attachment_1.xlsx").read_bytes())
        o = decode_objection(raw)
        if (
            o.ref != r.doc
            or o.code != r.code
            or o.share != 1
            or o.current != "YES"
            or raw["L22"] != "LORAIN"
            or not same_amount(o.kg, c.kg)
            or raw["F7"] != US.upper()
        ):
            raise ValueError("Cannot confirm old tube route")
        examples += 1

    out = {"native_checks": examples}
    for name, items in groups(links, lambda item: SIZE[item[0].code]).items():
        once = {r.doc: r for r, c in items}
        out[name] = {
            "links": len(items),
            "requests": len(once),
            "unique_t": round(fsum(r.tonnes for r in once.values()), 3),
            "current_lorain_only": sum(
                c.current == "YES" and cities(c) == ("LORAIN",) for r, c in items
            ),
            "current_any_lorain": sum(
                c.current == "YES" and "LORAIN" in cities(c) for r, c in items
            ),
            "current_fairfield": sum(
                c.current == "YES" and "FAIRFIELD" in cities(c) for r, c in items
            ),
            "line_pipe_1080_only_lorain": sum(
                r.code == "7304191080" and cities(c) == ("LORAIN",) for r, c in items
            ),
            "codes": len(set(r.code for r, c in items)),
        }
    return out


def pairs(a, b, by):
    """Sharp change in the denial fraction on maximum one-to-one matches.

    In each matched cell pick m=min(n0,n1). For t=0,1 with d_t denials,
    at least max(0,m+d_t-n_t) and at most min(m,d_t) are selectable.
    Extremes are jointly attainable given just those cell restrictions.
    No assumption that two rows represent the same actual order.
    """
    ga, gb = [groups(rows, lambda p: by(p[0])) for rows in (a, b)]
    n = lo = hi = 0
    buyers = set()
    common = sorted(set(ga) & set(gb))
    for k in common:
        v, w = ga[k], gb[k]
        m = min(len(v), len(w))
        before = sum(t for x, t in v)
        after = sum(t for x, t in w)
        lo += max(0, m + after - len(w)) - min(before, m)
        hi += min(after, m) - max(0, m + before - len(v))
        n += m
        buyers.update(x.buyer for x, t in v)
    return {
        "cells": len(common),
        "pairs": n,
        "buyers": len(buyers),
        "difference_count": [lo, hi],
        "change_range": [round(lo / n, 7), round(hi / n, 7)] if n else None,
    }


def stress(a, b):
    def base(x):
        return x.buyer, x.code

    def source(x):
        return (*base(x), x.origins)

    def exact(x):
        return (*source(x), x.kg)

    def key(v):
        return [len(v), sum(y for r, y in v)]

    return {
        "before": key(a),
        "after": key(b),
        "dominant_buyer": [key([(r, y) for r, y in v if r.buyer == NATIONAL]) for v in (a, b)],
        "buyer_product": pairs(a, b, base),
        "also_china": pairs(a, b, lambda r: (*base(r), r.china)),
        "also_origins": pairs(a, b, source),
        "also_kg": pairs(a, b, exact),
        "without_dominant": pairs(
            [(r, y) for r, y in a if r.buyer != NATIONAL],
            [(r, y) for r, y in b if r.buyer != NATIONAL],
            base,
        ),
    }


def disposition(z):
    return [
        len(z),
        sum(e.late == "DENIED" for e in z),
        sum(e.late == "GRANTED" for e in z),
        tonnes(z),
        len({e.r.buyer for e in z}),
    ]


def table(rows):
    out = {}
    for i in range(4):
        z = [e for e in rows if (e.r.day.month - 1) // 3 == i]
        sole = [e for e in z if e.unique == {US}]
        out[str(i + 1)] = {
            "all": disposition(z),
            "sole": disposition(sole),
            "none": disposition([e for e in z if not e.names]),
            "rivals": disposition([e for e in z if e.names and US not in e.unique]),
            "multi_with_us": disposition([e for e in z if US in e.unique and len(e.unique) > 1]),
            "china_sole_seller": disposition([e for e in sole if e.r.china]),
            "other_sole_seller": disposition([e for e in sole if not e.r.china]),
            "early_sole_decisions": dict(Counter(e.early for e in sole)),
        }
    return out


def plant(z, reopen, lag=0):
    """Gross output only. One 365-day interval per annual request."""

    def active(start, end):
        return Rate("Lorain", start, end, LORAIN_T / (366 if start.year == 2020 else 365))

    first = date(2020, 1, 1)
    last = date(2022, 1, 1)
    if lag < 0 or lag > 90:
        raise ValueError("Unsupported lag")
    july = date(2020, 7, 1)
    jan = date(2021, 1, 1)
    rates = [active(first, LOST)]
    if reopen == "always":
        rates.append(active(LOST, jan))
    elif reopen == "july":
        rates.append(active(july, jan))
    elif reopen not in ("jan", "never"):
        raise ValueError("Unknown idling path")
    if reopen != "never":
        rates.append(active(jan, last))
    if lag:
        if reopen != "always":
            raise ValueError("No actual production evidence in 2022")
        # Extend the hypothetical continuously open mill only.
        rates.append(active(last, last + timedelta(days=lag)))
        last += timedelta(days=lag)
    jobs = []
    for e in z:
        a = e.r.day + timedelta(days=lag)
        b = a + timedelta(days=365)
        if a < first or b > last:
            raise ValueError("Missing production window")
        jobs.append(Lot(a, b, ("Lorain",), e.r.tonnes))
    result = summarize(jobs, rates)
    return {
        k: result[k]
        for k in ("jobs", "t", "single_fail", "common_ratio", "max_uniform_t", "max_check_error_t")
    } | {
        "cap_t": result["certificate"]["capacity_t"],
        "binding_t": result["certificate"]["demand_t"],
        "covered_t": result["call_1"]["covered_t"],
    }


def investigate(book, folder, episodes):
    all_tubes = [e for e in episodes if e.r.code in SIZE and e.r.day.year == 2020]
    big = [e for e in all_tubes if SIZE[e.r.code] == "large"]
    sole = [e for e in big if e.unique == {US}]
    if not sole or any(e.names and e.unique != {US} for e in big):
        raise ValueError("No unique portal attribution")

    def select(rows, j):
        return [
            (e.r, int(e.late == "DENIED"))
            for e in rows
            if e.late in RESOLVED and (e.r.day.month - 1) // 3 + 1 == j
        ]

    def balanced(e):
        return abs(fsum(v or 0 for k, v in e.r.portions) - (e.r.kg or 0)) < 1

    ok = [e for e in sole if balanced(e)]
    slim = [e for e in sole if e.r.tonnes < 10000]
    giant = [e for e in sole if e.r.tonnes >= 10000]

    def one_line(e):
        k = max((v or 0 for _, v in e.r.portions), default=0)
        return replace(e, r=replace(e.r, kg=min(k, e.r.kg))) if k else e

    bundles = groups(slim, lambda e: (e.r.buyer, e.r.day, e.r.code, e.r.kg, e.r.origins))
    unique = [v[0] for v in bundles.values()]
    if not giant or len({(e.r.code, e.r.buyer, e.r.day) for e in giant}) != 1:
        raise ValueError("Extreme quantities are not one batch")
    # Reopenings are stresses. The two reports continue to describe idling.
    return {
        "annual_gross_t": round(LORAIN_T, 3),
        "old": site_match(book, folder),
        "quarters": {
            k: table(v)
            for k, v in [
                ("large", big),
                ("discovery", [e for e in big if e.r.code in DISCOVERY]),
                ("other_large", [e for e in big if e.r.code not in DISCOVERY]),
                ("small", [e for e in all_tubes if SIZE[e.r.code] == "small"]),
                ("straddle", [e for e in all_tubes if SIZE[e.r.code] == "straddle"]),
                ("balanced", ok),
            ]
        },
        "matches": {
            k: stress(select(v, i), select(v, j))
            for k, v, i, j in [
                ("sole", sole, 1, 3),
                ("discovery", [e for e in sole if e.r.code in DISCOVERY], 1, 3),
                ("other_large", [e for e in sole if e.r.code not in DISCOVERY], 1, 3),
                ("rebound", sole, 3, 4),
                ("all", big, 1, 3),
                ("balanced", ok, 1, 3),
            ]
        },
        "after": {
            "receipt": disposition([e for e in sole if e.r.day >= LOST]),
            "earliest_mark": disposition([e for e in sole if min(e.dates) >= LOST]),
            "latest_mark": disposition([e for e in sole if max(e.dates) >= LOST]),
            "only_china": disposition([e for e in sole if e.r.day >= LOST and e.r.sole_china]),
        },
        "giant": {
            "raw": disposition(giant),
            "balanced": sum(balanced(e) for e in giant),
            "sum_parts_t": round(fsum(v or 0 for e in giant for k, v in e.r.portions) / 1000, 3),
            "distinct_totals": len({e.r.tonnes for e in giant}),
            "distinct_origin_lists": len({e.r.origins for e in giant}),
        },
        "delay_sensitivity": {
            str(lag): plant([e for e in slim if e.late == "DENIED"], "always", lag)
            for lag in (30, 60, 90)
        },
        "frontier": {
            label: {s: plant(z, s) for s in ("always", "never", "july", "jan")}
            for label, z in [
                ("all", sole),
                ("under_10kt", slim),
                ("same_day_signature", unique),
                ("one_line", [one_line(e) for e in sole]),
                ("one_line_and_signature", [one_line(e) for e in unique]),
                ("balanced", ok),
                ("denied_under_10kt", [e for e in slim if e.late == "DENIED"]),
                ("denied_balanced", [e for e in ok if e.late == "DENIED"]),
                ("china_under_10kt", [e for e in slim if e.r.china]),
                ("sole_china", [e for e in slim if e.r.sole_china]),
                ("other_under_10kt", [e for e in slim if not e.r.china]),
            ]
        },
    }


def decision_changes(root, episodes):
    """Ex post explanation of the first disposition test's reversal.

    Look only at how accurately the digit-only references match prior grants.
    Here through December and the later snapshot for those prior filings.
    The next protocol correctly limits calibration to the earlier vintage.
    """
    from objection_inputs import PRE, clean, hts, portal_rows, request, us_date
    from objection_route import START, STOP

    by_id = {e.r.doc: e for e in episodes}
    cohorts = {"all": [], "match": [], "blank": [], "cited": [], "prior_sole_us": []}
    previous = []
    for header, row in portal_rows(root):
        if not START <= us_date(row[header.index("received_date")]) < STOP:
            continue
        if SIZE.get(hts(row[header.index("hts")])) != "large":
            continue
        label = clean(row[header.index("11/09 status")])
        if label not in RESOLVED:
            continue
        r = request({key: row[i] for i, key in enumerate(header) if key in PRE}, True)
        v = clean(row[header.index("previous_bis")])
        t = (r, int(label == "DENIED"))
        cohorts["all"].append(t)
        prior = by_id.get(int(v)) if v.isascii() and v.isdigit() else None
        if (
            prior
            and prior.late == "GRANTED"
            and prior.r.code == r.code
            and prior.r.buyer == r.buyer
        ):
            previous.append(prior.r.doc)
            cohorts["match"].append(t)
            if prior.unique == {US}:
                cohorts["prior_sole_us"].append(t)
        elif v:
            cohorts["cited"].append(t)
        else:
            cohorts["blank"].append(t)
    if len(cohorts["all"]) != 1613:
        raise ValueError("Different discovery sample")
    out = {"distinct_previous": len(set(previous)), "by_history": {}}
    for k, z in cohorts.items():
        a = [item for item in z if item[0].day.month <= 4]
        b = [item for item in z if item[0].day.month > 4]
        out["by_history"][k] = stress(a, b)
    # Even matching every possible repeated cell may leave most rows unmatched.
    out["match_vs_blank"] = pairs(
        cohorts["match"], cohorts["blank"], lambda r: (r.buyer, r.code, r.day.month)
    )
    return out
