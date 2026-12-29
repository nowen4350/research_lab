"""What has to mean the same thing for two affirmative answers to collide?"""

import zipfile
from collections import Counter, defaultdict
from math import fsum
from xml.etree.ElementTree import ParseError

from objection_archive import SLAB_CODES, unpack
from objection_capture import FIRST, NEXT, missing, panel
from objection_forms import cells, compatible, decode_objection, decode_request, same_amount
from objection_ledger import disposition


def load(folder, book, inputs):
    rows, docs = panel(book)
    needs, offers, original = inputs
    needs = needs.copy()
    offers = offers.copy()
    first, second = folder / FIRST, folder / NEXT
    states = {}
    errors = Counter()
    late = missing(first, docs)
    counts = {}
    for path, take in ((first, docs), (second, late)):
        inventory = Counter()
        for doc, state, raw in unpack(path, take):
            if doc in original:
                raise ValueError("Not a new source")
            if state == "compound" and "EncryptedPackage".encode("utf-16le") in raw:
                state = "protected"
            inventory[state] += 1
            if state == "zip":
                buyer = doc in book.requests
                try:
                    record = cells(raw)
                    if buyer:
                        needs[doc] = decode_request(record)
                    else:
                        offers[doc] = decode_objection(record)
                except (KeyError, ValueError, zipfile.BadZipFile, ParseError) as exc:
                    state = "other_sheet"
                    errors[("request" if buyer else "response") + "_" + type(exc).__name__] += 1
            states[doc] = state
        counts[path.name] = dict(inventory)
    if len(states) != len(docs) or sum(x == "zip" for x in states.values()) != len(needs) + len(
        offers
    ) - len(inputs[0]) - len(inputs[1]):
        raise ValueError("Coverage mismatch")
    return (
        rows,
        needs,
        offers,
        {
            "new": len(docs),
            "passes": counts,
            "final": dict(Counter(states.values())),
            "errors": dict(errors),
            "new_needs": len(needs) - len(inputs[0]),
            "new_offers": len(offers) - len(inputs[1]),
        },
    )


def compare_specs(x, y, *, chem=False):
    """Distinguish omissions from a directly incompatible numeric interval."""
    if len(x) != len(y) or not x:
        raise ValueError("Axes differ")
    known = 0
    same = True
    missing = False
    tol = 1e-10
    for (a, b), (c, d) in zip(x, y, strict=True):
        if all(v is None for v in (a, b, c, d)):
            continue
        if None in (a, b, c, d) or a > b or c > d or (chem and max(b, d) > 1):
            missing = True
            continue
        if max(a, c) > min(b, d) + tol:
            return "disjoint", known
        same &= max(abs(a - c), abs(b - d)) <= tol
        known += 1
    if missing:
        return "uncertain", known
    if not known:
        return "absent", 0
    return ("same" if same else "overlap"), known


def checks(n, o):
    chem, cn = compare_specs(n.chem, o.chem, chem=True)
    axes = n.dims + n.other_axes
    other = o.dims + o.other_axes
    physical, dn = compare_specs(axes, other)
    if len(axes) != 9 or len(n.chem) != 24:
        raise ValueError("Unexpected form")
    dimensions, geo = compare_specs(axes[:6], other[:6])
    carbon, carbon_n = compare_specs([n.chem[4]], [o.chem[4]], chem=True)
    aligned = (
        chem in {"same", "overlap"}
        and physical in {"same", "overlap"}
        and dimensions in {"same", "overlap"}
        and geo
        and any(b and b > 0 for _, b in axes[:6])
        and carbon_n
        and carbon != "disjoint"
    )
    shipment = (
        o.ship is not None
        and o.transit is not None
        and o.make is not None
        and o.ship >= o.make > 0
        and o.transit >= 0
        and (n.lead or 0) > 0
    )
    quick = shipment and o.ship + o.transit <= n.lead
    exact = bool(aligned and chem == physical == "same")
    return {
        "delivery_numeric": shipment,
        "no_slower": quick,
        "within_56": shipment and o.ship + o.transit <= 56,
        "make_by_56": shipment and o.make <= 56,
        "over_56": shipment and o.ship + o.transit > 56,
        "slower": shipment and not quick,
        "same_chemistry_24": chem == "same" and cn == 24,
        "disjoint": chem == "disjoint" or physical == "disjoint",
        "comparable": bool(aligned),
        "exact_reported": exact,
        "fast_comparable": bool(aligned and quick),
        "fast_exact": exact and quick,
        "fast_even_30": exact and quick and o.ship + o.transit + 30 <= n.lead,
        "fast_no_similar": exact and quick and o.similar == "NO",
        "fast_make_by_56": exact and quick and o.make <= 56,
        "fast_no_prior": exact and quick and o.history == "NO",
        "fast_claimed_before": exact and quick and o.history == "YES",
        "fast_full_chemistry": bool(aligned and quick and chem == "same" and cn == 24),
        "all_33_numeric": cn == 24 and dn == 9 and aligned,
        "all_33_and_fast": cn == 24 and dn == 9 and aligned and quick,
        "prior_attempt": o.history == "YES",
    }


def fractions(q, buyer, shares):
    """Sharp comparison range on a common-sense, common-time interpretation.

    A seller's fraction is a lower bound on total domestic ability. Use max,
    never sum. Missing fraction(s) can be anything in the unit interval.
    """
    if q < 0 or not shares or any(x is not None and not 0 <= x <= 1 for x in [buyer, *shares]):
        raise ValueError("Bad support")
    u = buyer if buyer is not None else 0
    m = max(s or 0 for s in shares)
    a = 1 if buyer is None else buyer
    b = 1 if None in shares else m
    return q * max(0, u + m - 1), q * max(0, a + b - 1)


def grade(rows, needs, offers, book):
    by = defaultdict(list)
    for r, c in rows:
        by[r.doc].append((r, c))
    stages = defaultdict(dict)
    diagnostic = Counter()
    links = Counter()
    exact_history = Counter()
    restricted = defaultdict(list)
    range_t = []
    status = defaultdict(Counter)
    for doc, pairs in by.items():
        r = pairs[0][0]
        n = needs.get(doc)
        valid = (
            n is not None
            and bool(r.code)
            and r.code == n.code
            and same_amount(r.kg, n.kg)
            and r.tonnes > 0
        )
        report = (
            n.unavailable
            if valid and n.unavailable is not None and 0 <= n.unavailable <= 1
            else None
        )
        diagnostic["buyer_available"] += int(n is not None)
        diagnostic["buyer_matches"] += int(valid)
        diagnostic["buyer_fraction"] += int(report is not None)
        diagnostic["bulk_buyer_agrees"] += int(report is not None and report == r.unavailable)
        diagnostic["bulk_within_rounding"] += int(
            report is not None and r.unavailable is not None and abs(report - r.unavailable) <= 2e-7
        )

        def mark(name, r=r):
            stages[name][r.doc] = r

        mark("total")
        shares = []
        best = defaultdict(float)
        for req, c in pairs:
            if req != r:
                raise ValueError("Unstable request")
            o = offers.get(c.doc)
            diagnostic["objections"] += 1
            diagnostic["seller_available"] += int(o is not None)
            if not valid or not compatible(r, n, o) or o.share is None:
                shares.append(None)
                continue
            diagnostic["matched_timely"] += 1
            shares.append(o.share)
            mark("timely_share")
            if report is None:
                continue
            mark("both_shares")
            if o.share + report > 1 + 1e-10:
                mark("disagree")
            if o.current != "YES" or o.substitute:
                continue
            best["current"] = max(best["current"], o.share)
            screens = checks(n, o)
            if o.share + report > 1 + 1e-10:
                mark("disagree_current")
            if report == o.share == 1:
                mark("both_full")
                links["both_full"] += 1
                for k, flag in screens.items():
                    if flag:
                        mark(k)
                        links[k] += 1
                        if k == "fast_exact":
                            exact_history[
                                f"{compare_specs(n.chem, o.chem, chem=True)[1]}_of_24"
                            ] += 1
            for k, flag in screens.items():
                if k in {"no_slower", "fast_comparable", "fast_full_chemistry"} and flag:
                    best[k] = max(best[k], o.share)
        for k in ("current", "no_slower", "fast_comparable", "fast_full_chemistry"):
            restricted[k].append(fractions(r.tonnes, report, [best[k]])[0])
        range_t.append(fractions(r.tonnes, report, shares))
        if all(q is not None for q in shares):
            mark("all_sellers_read")
        for k in ("both_full", "fast_comparable", "fast_exact", "total"):
            if doc in stages[k]:
                status[k][disposition(book.flags[doc])] += 1
    out = {}
    for name in (
        "total",
        "all_sellers_read",
        "timely_share",
        "both_shares",
        "disagree",
        "disagree_current",
        "both_full",
        "delivery_numeric",
        "no_slower",
        "within_56",
        "make_by_56",
        "slower",
        "over_56",
        "prior_attempt",
        "same_chemistry_24",
        "disjoint",
        "comparable",
        "exact_reported",
        "fast_comparable",
        "fast_exact",
        "fast_even_30",
        "fast_no_similar",
        "fast_make_by_56",
        "fast_no_prior",
        "fast_claimed_before",
        "fast_full_chemistry",
        "all_33_numeric",
        "all_33_and_fast",
    ):
        sample = stages[name].values()
        out[name] = [
            len(sample),
            round(fsum(r.tonnes for r in sample), 3),
            len({r.buyer for r in sample}),
        ]
    return {
        "by_stage": out,
        "audit": dict(diagnostic),
        "links_after_full": dict(links),
        "fast_exact_chemistry": dict(exact_history),
        "restricted_lower_t": {k: round(fsum(v), 3) for k, v in restricted.items()},
        "disputed_t": [round(fsum(v), 3) for v in zip(*range_t, strict=True)],
        "outcomes": {k: dict(v) for k, v in status.items()},
    }


def study(folder, book, inputs, trade):
    from objection_line import survey

    rows, needs, offers, summary = load(folder, book, inputs)
    matched = [(r, c) for r, c in rows if r.china]
    controls = [(r, c) for r, c in rows if c.doc in inputs[2]]
    sections = {
        "slab": [(r, c) for r, c in book.pairs() if r.code in SLAB_CODES],
        "comparison": controls,
        "comparison_ex_china": [(r, c) for r, c in controls if not r.china],
        "china": matched,
        "sole": [(r, c) for r, c in matched if r.sole_china],
        "china_others": [(r, c) for r, c in matched if not r.sole_china],
    }
    if len(controls) != 390 or len(matched) != 1261:
        raise ValueError("Scope changed")
    return {
        "coverage": summary,
        "columns": ["requests", "t", "buyers"],
        **{name: grade(take, needs, offers, book) for name, take in sections.items()},
        "line": survey(folder, book, inputs, rows, needs, offers, trade),
    }
