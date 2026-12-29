"""Aggregate evidence, with request, document, claim and seller denominators separate."""

from collections import Counter
from datetime import timedelta
from math import fsum

from objection_archive import SELLERS, SLAB_CODES
from objection_forms import CSI, audit_forms, compare, compatible, same_amount
from objection_inputs import OLD_END
from objection_ledger import amount, count, groups
from objection_supply import NET, US_CAP, orders


def metrics(rows):
    """rows are (request, linked claim, original offer if readable)."""
    seen = [(r, c, o) for r, c, o in rows if o is not None]
    nok = [(r, c, o) for r, c, o in seen if r.doc == o.ref]
    total = sum(r.tonnes for r, c, o in rows)
    supported = fsum(r.tonnes * o.share for r, c, o in nok if o.share is not None)
    missing = fsum(r.tonnes for r, c, o in rows if o is None or r.doc != o.ref or o.share is None)
    return {
        "sought": count(r for r, c, o in rows),
        "read": count(r for r, c, o in seen),
        "same_request": count(r for r, c, o in nok),
        "request_code": sum(r.code == o.code and bool(o.code) for r, c, o in seen),
        "request_qty": sum(same_amount(r.kg, o.kg) for r, c, o in seen),
        "transcribed_qty": sum(same_amount(c.kg, o.kg) for r, c, o in seen),
        "transcribed_current": sum(c.current == o.current for r, c, o in seen),
        "transcribed_similar": sum(c.similar == o.similar for r, c, o in seen),
        "native_similar_known": sum(bool(o.similar) for r, c, o in seen),
        "transcribed_similar_known": sum(bool(c.similar) for r, c, o in seen),
        "fraction_on_time": dict(Counter(str(o.share) for r, c, o in nok)),
        "substitute_comment": sum(o.substitute for r, c, o in nok),
        "finished_comment": sum(o.finished for r, c, o in nok),
        "proprietary_comment": sum(o.proprietary for r, c, o in nok),
        "timely_kg_on_repeated_request": [
            round(supported * 1000, 3),
            round((supported + missing) * 1000, 3),
        ],
        "timely_share_bounds": [
            round(supported / total, 8),
            round((supported + missing) / total, 8),
        ],
    }


def match_table(rows, needs):
    strict = [(r, c, o) for r, c, o in rows if compatible(r, needs[r.doc], o)]
    positive = [(r, c, o) for r, c, o in strict if o.current == "YES" and o.share == 1]
    assertions = [(r, c, o) for r, c, o in positive if needs[r.doc].unavailable == 1]
    later = [
        (r, c, o)
        for r, c, o in assertions
        if o.ship is not None and o.transit is not None and o.ship + o.transit > needs[r.doc].lead
    ]
    return {
        "consistent": count(r for r, c, o in strict),
        "consistent_immediate_full": count(r for r, c, o in positive),
        "both_extremes": count(r for r, c, o in assertions),
        "distinct_both": count({r.doc: r for r, c, o in assertions}.values()),
        "known_delivery": sum(o.ship is not None and o.transit is not None for r, c, o in positive),
        "faster_import": count({r.doc: r for r, c, o in later}.values()),
        "faster_documents": len(later),
        "prior_sale_or_attempt": sum(o.history == "YES" for r, c, o in positive),
        "equivalence_requested": sum(o.tested == "YES" for r, c, o in positive),
        "chemistry": dict(Counter(compare(needs[r.doc].chem, o.chem) for r, c, o in positive)),
        "dimensions": dict(
            Counter(compare(needs[r.doc].dims, o.dims, False) for r, c, o in positive)
        ),
    }


def survey(book, first, inputs):
    needs, offers, available = inputs
    unique = {r.doc: r for r, c in book.pairs() if r.code in SLAB_CODES}
    if unique.keys() != needs.keys():
        raise ValueError("Slab scope does not have full buyer coverage")
    result = {"first_pass": audit_forms(book, first), "combined": audit_forms(book, inputs)}
    docs = sorted(i for i in available if i not in needs)
    replies = [(r, c, offers.get(c.doc)) for r, c in book.pairs() if c.doc in available]
    if len(replies) != len(docs):
        raise ValueError("Unmatched response documents")
    result["outside_codes"] = metrics([(r, c, o) for r, c, o in replies if r.doc not in needs])
    result["offers"] = {}
    for name in SELLERS:
        rows = [(r, c, o) for r, c, o in replies if c.seller == name and r.doc in needs]
        result["offers"][name] = {**metrics(rows), **match_table(rows, needs)}
    relevant = [(r, c, o) for r, c, o in replies if r.doc in needs and o is not None]
    result["only_timely"] = dict(
        Counter(f"{o.share}/{o.ship}/{o.make}/{o.transit}" for _, _, o in relevant)
    )
    result["domestic_report_100"] = sum(n.unavailable == 1 for n in needs.values())
    result["buyers"] = {}
    for buyer, reqs in groups(unique.values(), lambda r: r.buyer).items():
        forms = [needs[r.doc] for r in reqs]
        # Same string of measures can cover several origins or grades.
        result["buyers"][buyer] = {
            "requests": count(reqs),
            "annual_historical_kg": amount(n.past for n in forms),
            "zero_history": sum(n.past == 0 for n in forms),
            "distinct_history": len({n.past for n in forms}),
            "shipment_counts": dict(Counter(str(n.shipments) for n in forms)),
            "lead_days": dict(Counter(str(n.lead) for n in forms)),
            "chemistry_dimension_profiles": len({(n.chem, n.dims) for n in forms}),
            "past_over_5_3mt": sum(n.past > 5.3e9 for n in forms),
        }
    result["below_request_history"] = count(r for i, r in unique.items() if needs[i].past < r.kg)
    result["history_ex_calvert"] = amount(
        n.past for d, n in needs.items() if not unique[d].buyer.startswith("AM/NS")
    )
    return result


def follow_on(book, inputs):
    """A hard, incremental-one-year reservation falsifier. No post-decision features."""
    _, offers, _ = inputs
    early = orders(book, inputs, "csi")
    menu = [r for r in book.requests.values() if r.day <= OLD_END and r.code in SLAB_CODES]
    result = {"menu": count(menu), "matched": count(x.req for x in early)}
    # Start of each offer can vary by up to the full initial objection period.
    a = min(x.req.day for x in early)
    b = max(x.req.day for x in early) + timedelta(days=30)
    end = b + timedelta(days=365)
    upper_melt = sum(US_CAP.values()) * 1000 * NET * (end - a).days / 365
    tonnes = sum(x.tonnes for x in early)
    result.update(
        first=a.isoformat(),
        last_plus_30=b.isoformat(),
        end_exclusive=end.isoformat(),
        gross_upper_t=round(upper_melt, 3),
        over_gross_t=round(tonnes - upper_melt, 3),
    )
    for lag in (30, 45, 60):
        cutoff = max(x.req.day for x in early) + timedelta(days=lag)
        later = [r for r in menu if r.day > cutoff]
        pos = [
            r
            for r in later
            if any(
                c.seller == SELLERS[1] and c.current == "YES" for c in book.claims.get(r.doc, ())
            )
        ]
        native = [
            r
            for r in pos
            if any(
                c.seller == SELLERS[1]
                and (o := offers.get(c.doc))
                and o.ref == r.doc
                and o.current == "YES"
                and o.share == 1
                for c in book.claims[r.doc]
            )
        ]
        result[str(lag)] = {
            "after": cutoff.isoformat(),
            "later": count(later),
            "yes": count(pos),
            "native": count(native),
            "non_csi_yes": count(r for r in pos if r.buyer != CSI),
            "buyers": len({r.buyer for r in later}),
        }
    return result
