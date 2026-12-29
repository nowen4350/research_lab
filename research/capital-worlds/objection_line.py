"""A separate single-location check with the supply side's own rate statements.

Post selection on measurement, including all the claims of the one seller in
the strict delivery comparison. No attempt to map a reported location to a
unique machine or a quoted capability to a contract.
"""

from collections import Counter
from datetime import timedelta
from itertools import combinations
from math import fsum

from objection_archive import unpack
from objection_cadence import deadlines
from objection_capture import missing, panel
from objection_customs import cap
from objection_flow import Lot, Rate, compress, frontier
from objection_forms import cells, compatible, decode_objection, decode_request, same_amount
from objection_ledger import count, disposition, groups
from objection_pairing import checks

LOCATION = ("site",)


def density(lots):
    """Necessary and sufficient constant flow rate for one preemptive plant.

    For an interval take jobs entirely confined to it. Each connected component
    of any union of job windows is such an interval. A weighted average of the
    component densities never exceeds their maximum. Check against general flow.
    """
    if not lots or any(x.plants != LOCATION for x in lots):
        raise ValueError("Expected one plant")
    release = sorted({x.start for x in lots})
    winner = (0.0,)
    for a in release:
        by = Counter()
        for x in lots:
            if x.start >= a:
                by[x.end] += x.demand
        total = 0
        for b, t in sorted(by.items()):
            total += t
            winner = max(winner, (365 * total / (b - a).days, a, b, total))
    annual, a, b, total = winner
    trial = Rate("site", release[0], max(x.end for x in lots), annual / 365)
    proof = frontier(compress(lots, [trial]))
    if abs(proof["ratio"] - 1) > 1e-7 or proof["gap"] > 2e-5:
        raise ArithmeticError("Unattained rate")
    return {
        "annual_t": round(annual, 6),
        "cut_t": round(total, 6),
        "days": (b - a).days,
        "residual_t": proof["gap"],
    }


def window(r, *, outer=False, inner=False):
    if outer and inner:
        raise ValueError("Choose one bracket")
    shift = timedelta(days=30)
    year = timedelta(days=365)
    return r.day if outer else r.day + shift, r.day + year if inner else r.day + year + shift


def annual(items, *, outer=False, inner=False):
    return [Lot(*window(r, outer=outer, inner=inner), LOCATION, r.tonnes) for r, c, n, o in items]


def cadence(items, mode):
    """First shipment clock, then evenly spaced through day 365.

    Require manufacture finished before handling and transit. All quantities
    can be manufactured from the common order date with free storage.
    """
    if mode not in ("buyer", "seller", "one", "annual"):
        raise ValueError("Unknown clock")
    lots = []
    for r, _c, n, o in items:
        start, end = window(r)
        size = int(n.shipments)
        if size != n.shipments:
            raise ValueError("Nonintegral shipment count")
        overhead = o.transit + o.ship - o.make
        if mode == "annual":
            due = [end]
        elif mode == "one":
            due = [start + timedelta(days=o.make)]
        else:
            lead = n.lead if mode == "buyer" else o.ship + o.transit
            due = deadlines(start, size, lead, overhead)
        lots.extend(Lot(start, t, LOCATION, r.tonnes / len(due)) for t in due)
    return lots


def strict(rows, needs, offers):
    result = []
    for r, c in rows:
        n, o = needs.get(r.doc), offers.get(c.doc)
        if (
            compatible(r, n, o)
            and o.current == "YES"
            and not o.substitute
            and o.share is not None
            and n.unavailable is not None
            and 0 <= n.unavailable <= 1
            and o.share + n.unavailable > 1 + 1e-10
            and checks(n, o)["fast_comparable"]
        ):
            result.append((r, c, n, o))
    return result


def select_more(book, seller, first):
    """Follow the same literal seller name and the LLC suffix on the other side."""
    pairs = [(r, c) for r, c in book.pairs() if c.seller == seller]
    old = set(first) | set(panel(book)[1])
    rest = sorted(({r.doc for r, c in pairs} | {c.doc for r, c in pairs}) - old)
    intake = sorted(
        r.doc
        for r in book.requests.values()
        if r.day.year == 2018 and r.buyer == seller + ", LLC" and r.code.startswith("7304")
    )
    if (len(pairs), len(rest), len(intake)) != (408, 290, 93) or set(intake) & (old | set(rest)):
        raise ValueError("Different name expansion")
    return pairs, rest, intake


def augment(folder, book, needs, offers, first, seller):
    pairs, rest, intake = select_more(book, seller, first)
    more = missing(folder / "rest.tar.xz", rest)
    count_new = Counter()
    for path, docs in (("rest.tar.xz", rest), ("rest2.tar.xz", more), ("upstream.tar.xz", intake)):
        for i, state, data in unpack(folder / path, docs):
            if state != "zip":
                continue
            d = cells(data)
            if i in needs or i in offers:
                raise ValueError("Duplicate native form")
            if i in book.requests:
                needs[i] = decode_request(d)
            else:
                offers[i] = decode_objection(d)
            count_new[path] += 1
    if sum(count_new.values()) != len(rest) + len(intake):
        raise ValueError("Expanded receipts missing")
    return pairs, intake, dict(count_new)


def once(data):
    return [
        row[0] for row in groups(sorted(data, key=lambda v: v[1].doc), lambda v: v[0].doc).values()
    ]


def exact_case(items, book):
    unique = once(items)
    reqs = [r for r, c, n, o in unique]
    specs = groups(unique, lambda v: (v[2].chem, v[2].dims, v[2].other_axes))
    return {
        "links": len(items),
        "requests": len(reqs),
        "t": round(fsum(r.tonnes for r in reqs), 3),
        "all_sole": sum(r.sole_china for r in reqs),
        "buyers": len({r.buyer for r in reqs}),
        "seller_count": len({c.seller for r, c, n, o in unique}),
        "codes": len({r.code for r in reqs}),
        "prior_no": sum(o.history == "NO" for r, c, n, o in unique),
        "mother_input": sum("MOTHER TUBE" in n.explanation for r, c, n, o in unique),
        "claims_standard": sum("STANDARD PRODUCT" in o.capability_note for r, c, n, o in unique),
        "zero_intervals": dict(
            Counter(sum(a == b == 0 for a, b in n.chem) for r, c, n, o in unique)
        ),
        "share_pairs": dict(Counter(f"{n.unavailable}/{o.share}" for r, c, n, o in unique)),
        "times": dict(Counter(f"{n.lead}/{o.make}/{o.ship}/{o.transit}" for r, c, n, o in unique)),
        "sum_past_t": round(fsum(n.past or 0 for r, c, n, o in unique) / 1000, 3),
        "three_past_within_one_kg": sum(
            n.past is not None and abs(n.kg - 3 * n.past) <= 1 for r, c, n, o in unique
        ),
        "specifications": len(specs),
        "max_once_per_spec_t": round(
            fsum(max(r.tonnes for r, c, n, o in rows) for rows in specs.values()), 3
        ),
        "status": dict(Counter(disposition(book.flags[r.doc]) for r in reqs)),
        "status_mixed_specs": sum(
            len({disposition(book.flags[r.doc]) for r, c, n, o in rows}) > 1
            for rows in specs.values()
        ),
        "rates": {k: density(cadence(unique, k)) for k in ("buyer", "seller", "one", "annual")},
    }


def episode(items, book, trade):
    """Largest common amount at the smallest reported capacity."""
    lowest = min(o.named[0][2] for r, c, n, o in items)
    candidates = [row for row in items if row[-1].named[0][2] == lowest]
    largest = max(r.tonnes for r, c, n, o in candidates)
    same = [row for row in candidates if row[0].tonnes == largest]
    single = [row for row in same if len(book.claims[row[0].doc]) == 1]
    if (
        len(single) != 3
        or len(same) != 4
        or {r.doc for r, c, n, o in same} != {15855, 15868, 15880, 15905}
    ):
        raise ValueError("Summary attachment link changed")
    if not all(
        n.kg == o.kg == 1500000
        and n.shipments == 5
        and n.past == 51000000
        and (n.unavailable, n.lead, o.make, o.ship, o.transit) == (0.85, 150, 50, 60, 7)
        and (n.chem, n.dims, n.other_axes) == (o.chem, o.dims, o.other_axes)
        and "1,500,000 KG" in o.capability_note
        and "FAR MORE" in o.capability_note
        and o.named[0][2:4] == (1700, 0.65)
        and disposition(book.flags[r.doc]) == "denied_production"
        for r, c, n, o in same
    ):
        raise ValueError("Episode no longer homogeneous")
    if len({(r.day, r.received, r.buyer) for r, c, n, o in same}) != 1:
        raise ValueError("More than one batch")
    diameters = sorted(n.other_axes[1] for r, c, n, o in same)
    if not all(a <= b < c <= d for (a, b), (c, d) in combinations(diameters, 2)):
        raise ValueError("Overlapping size bands")
    result = {
        "gross": lowest,
        "spare_if_constant": round(lowest * 0.35, 3),
        "od_bands": len(diameters),
        "market_import_share": 43258 / (43258 + 7230),
        "all_japan": sum(set(r.origins) == {"JAPAN"} for r, c, n, o in same),
        "no_origin_parts": sum(not any(n for _, n in r.portions) for r, c, n, o in same),
        "all_three_in_one_code": len({r.code for r, c, n, o in single}) == 1,
        "no_prior_attempt_or_sale": sum(o.history == "NO" for r, c, n, o in same),
        "joint_numeric_chemistry": sorted(
            sum(a is not None and b is not None for a, b in n.chem) for r, c, n, o in same
        ),
    }
    for name, batch in [("one", single[:1]), ("three", single), ("four", same)]:
        rates = {k: density(cadence(batch, k)) for k in ("buyer", "seller", "one", "annual")}
        rates["wide"] = density(annual(batch, outer=True))
        result[name] = {
            "n": len(batch),
            "rates": rates,
            "max_call_gross": {k: round(lowest / s["annual_t"], 9) for k, s in rates.items()},
            "imports": cap([r for r, c, n, o in batch], trade[2018], trade[2019]),
        }
    return result


def bounded(reqs, budget):
    """Worst attainable annual density with linked country-capacity constraints.

    Maximize first over the interval, then over all drawers of the import
    allowance. Calls outside that interval can be set to zero. Each included
    request has the same deadline offset, so its posting date determines both
    extrema. The allowance must be nondecreasing in the eligible set.
    """
    dates = sorted({r.day for r in reqs})
    if not dates:
        raise ValueError("Empty interval study")
    if any(abs(r.tonnes * 1000 - round(r.tonnes * 1000)) > 1e-6 for r in reqs):
        raise ValueError("Require integer kg in the joint test")
    scenarios = {"wide": 395, "post30": 365, "tight": 335}
    records = {k: (-1,) for k in scenarios}
    for i, a in enumerate(dates):
        for b in dates[i:]:
            batch = [r for r in reqs if a <= r.day <= b]
            value = budget(batch)
            if not 0 <= value <= fsum(r.tonnes for r in batch) + 1e-6:
                raise ValueError("Invalid allowance")
            for k, d in scenarios.items():
                days = (b - a).days + d
                records[k] = max(records[k], (365 * value / days, value, days))
    return {k: {"annual_t": round(v, 6), "cut_t": q, "days": t} for k, (v, q, t) in records.items()}


def summarize(data, book, trade):
    def selected(v):
        return disposition(book.flags[v[0].doc]) == "denied_production"

    def key(v):
        r, c, n, o = v
        return (r.buyer, r.code, n.chem, n.dims, n.other_axes)

    def peak(items, by):
        return [max(rows, key=lambda v: v[0].tonnes) for rows in groups(items, by).values()]

    def allowed(reqs):
        return cap(reqs, trade[2018], trade[2019])["max_listed_t"][0]

    def stats(items, stress=False):
        reqs = [r for r, c, n, o in items]
        return {
            "n": len(items),
            "t": round(fsum(r.tonnes for r in reqs), 3),
            "buyers": len({r.buyer for r in reqs}),
            "largest_t": round(max(r.tonnes for r in reqs), 3),
            "imports_t": allowed(reqs),
            **({"imports_rates": bounded(reqs, allowed)} if stress else {}),
            "rates": {
                k: density(annual(items, **opts))
                for k, opts in (
                    ("wide", {"outer": True}),
                    ("post30", {}),
                    ("tight", {"inner": True}),
                )
            },
        }

    out = {}
    for scope, items in (
        ("all", data),
        ("china", [v for v in data if v[0].china]),
        ("sole", [v for v in data if v[0].sole_china]),
    ):
        prod = [v for v in items if selected(v)]
        out[scope] = {
            "direct": stats(items, True),
            "production": stats(prod, True),
            "single_denial": stats([v for v in prod if len(book.claims[v[0].doc]) == 1]),
            "production_ex_large": stats([v for v in prod if v[0].tonnes < 900]),
            "peak_shape": stats(peak(items, key)),
            "peak_buyer": stats(peak(items, lambda v: v[0].buyer)),
            "peak_buyer_denied": stats(peak(prod, lambda v: v[0].buyer)),
            "by_report": {
                str(int(k)): stats(u)
                for k, u in groups(items, lambda v: v[-1].named[0][2]).items()
                if len(u) >= 5
            },
        }
    return out


def survey(folder, book, inputs, rows, needs, offers, trade):
    matched = strict([(r, c) for r, c in rows if r.china], needs, offers)
    [seller] = {c.seller for r, c, n, o in matched}
    pairs, intake, extra = augment(folder, book, needs, offers, inputs[2], seller)
    native = [(r, c, needs.get(r.doc), offers[c.doc]) for r, c in pairs]
    exact = [
        (r, c, n, o)
        for r, c, n, o in native
        if compatible(r, n, o)
        and r.tonnes > 0
        and o.share == 1
        and o.current == "YES"
        and not o.substitute
    ]
    unique = once(exact)
    places = {o.named[0][:2] for r, c, n, o in exact}
    if len(places) != 1 or not all(
        all(s for s in o.named[0][:2]) and not any(z[0] or z[1] for z in o.named[1:])
        for r, c, n, o in exact
    ):
        raise ValueError("Not one reported city")
    if any(
        len({o.named[0][2:4] for r, c, n, o in group}) > 1
        for group in groups(exact, lambda v: v[0].doc).values()
    ):
        raise ValueError("Conflicting repeat rates")
    return {
        "additional": extra,
        "input": upstream(book, intake, needs),
        "audit": {
            "links": len(pairs),
            "buyers_read": sum(n is not None for r, c, n, o in native),
            "covered": count({r.doc: r for r, c, n, o in native}.values()),
            "direct_links": len(exact),
            "full_shares": sum(o.share == 1 for r, c, n, o in native),
            "current": sum(o.current == "YES" for r, c, n, o in native),
            "site_rate_pairs": dict(
                Counter(f"{o.named[0][2]}/{o.named[0][3]}" for r, c, n, o in native)
            ),
            "annual_unique_t": sorted({o.named[0][2] for r, c, n, o in exact}),
            "direct_locations": len(places),
        },
        "tight": {
            key: exact_case([v for v in matched if (v[2].unavailable == 1) == full], book)
            for key, full in [("both_full", True), ("partial", False)]
        },
        "batch": episode(unique, book, trade),
        "panels": summarize(unique, book, trade),
    }


def upstream(book, docs, needs):
    reqs = [book.requests[k] for k in docs]
    if not all(r.code == needs[r.doc].code and same_amount(r.kg, needs[r.doc].kg) for r in reqs):
        raise ValueError("Different source and intake totals")
    return {
        "all": count(reqs),
        "by_family": {
            k: {
                "counts": count(v),
                "outcomes": dict(Counter(disposition(book.flags[r.doc]) for r in v)),
            }
            for k, v in groups(reqs, lambda r: r.code[:6]).items()
            if len(v) > 1
        },
        "hollow_bar": sum("HOLLOW BAR" in needs[r.doc].explanation for r in reqs),
        "redraw_or_mother": sum(
            any(
                word in needs[r.doc].explanation + " " + needs[r.doc].dimension_note
                for word in ("MOTHER", "REDRAW", "RAW MATERIAL")
            )
            for r in reqs
        ),
    }
