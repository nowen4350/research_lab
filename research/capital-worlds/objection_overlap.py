"""How much does the dated-archive argument depend on archival stability?

Two different exercises. One assumes a degree of support for the earlier
table in the later archive. Another assumes a maximum number of later links
which were absent or different earlier. Neither presumes a row crosswalk.
"""

from collections import Counter
from datetime import date
from math import fsum

from objection_archive import SELLERS, SLAB_CODES
from objection_ledger import groups, original

BENCHMARK_T = 81_600_000


def drift(pairs, table, cited, benchmark=BENCHMARK_T):
    """Upper bound for unique docket tonnes at a given level of support.

    If L earlier repeated *request* tonnes in this group are unsupported,
    then covered dockets contribute at most the observed unique amount U.
    Other groups add at most their entire repeated mass. Thus a national
    comparison at B requires L >= B - U - (T - group mass).
    """
    if not pairs or not 0 < cited <= table:
        raise ValueError("Need a nonempty table stratum")
    ids = {r.doc: r for r, c in pairs}
    supported = fsum(r.tonnes for r in ids.values())
    margin = benchmark - supported - (table - cited)
    return {
        "possible_support_t": round(supported, 3),
        "unsupported_needed_t": round(max(0.0, margin), 3),
        "unsupported_share_needed": round(max(0.0, margin / cited), 9),
        "upper_by_unsupported_share_t": {
            f"{v:g}": round(min(table, table - cited + supported + cited * v), 3)
            for v in (0, 0.01, 0.05, 0.1, 0.15, 0.2)
        },
    }


def retention(pairs, table, benchmark=BENCHMARK_T):
    """Sharp minimum repeated mass conditional on deleting k later links.

    Treat missing quantities as zero evidence. The removable overlap weights
    for a dossier with multiplicity m are m-1 copies of its mass. Losing k
    links can remove at most the k largest such weights.
    """
    grouped = groups((r for r, c in pairs), lambda r: r.doc)
    lost = sorted((lst[0].tonnes for lst in grouped.values() for _ in lst[1:]), reverse=True)
    excess = fsum(lost)
    minimum = None
    remainder = excess
    for k in range(len(lost) + 1):
        if table - remainder >= benchmark:
            minimum = k
            break
        if k < len(lost):
            remainder -= lost[k]
    return {
        "links": len(pairs),
        "unique": len(grouped),
        "repeated_surplus_t": round(excess, 3),
        "links_to_lose_before_possible": minimum,
        "upper_by_lost_links_t": {
            str(k): round(table - fsum(lost[k:]), 3) for k in (0, 5, 10, 25, 50, 100, 250, 499)
        },
    }


def audited(pairs, inputs):
    """Count partial replies and substitutes even in a deliberately generous bound.

    This comparison operates on repeated link mass only. It neither requires nor
    implies that partial capacity is actually available for a matching sale.
    Count unknowns as full and do not extrapolate a sample rate.
    """
    _, offers, available = inputs
    read = [(r, c, offers[c.doc]) for r, c in pairs if c.doc in offers]
    confirmed = [(r, c, o) for r, c, o in read if r.doc == o.ref and o.share is not None]
    known = fsum(r.tonnes for r, c, o in confirmed)
    total = fsum(r.tonnes for r, c in pairs)
    surplus = fsum(r.tonnes * (1 - o.share) for r, c, o in confirmed)
    return {
        "links": len(pairs),
        "total_t": round(total, 3),
        "targeted": sum(c.doc in available for r, c in pairs),
        "read": len(read),
        "share_verified": len(confirmed),
        "verified_weight_t": round(known, 3),
        "short_of_full_t": round(surplus, 3),
        "timely_even_substitutes_t": [round(known - surplus, 3), round(total - surplus, 3)],
        "share_counts": dict(Counter(str(o.share) for r, c, o in confirmed)),
        "current_yes_t": round(fsum(r.tonnes for r, c in pairs if c.current == "YES"), 3),
        "substitute_comment_t": round(fsum(r.tonnes for r, c, o in confirmed if o.substitute), 3),
        "with_china": sum(r.china for r, c, o in confirmed),
    }


def challenge(book, inputs, source):
    names, (_, kg, _) = original(source)
    table = kg / 1000
    pairs = list(book.pairs())
    leaders = [(r, c) for r, c in pairs if c.seller in SELLERS]
    out = {
        "all": drift(pairs, table, table),
        "three": drift(leaders, table, fsum(names[s][1] for s in SELLERS) / 1000),
        "retain": {
            f"through_{m}": retention(
                [(r, c) for r, c in pairs if r.day < date(2018, m + 1, 1)], table
            )
            for m in (6, 7, 8, 9)
        },
        "by_nov1": retention(pairs, table),
        "by_company": {
            s: audited([(r, c) for r, c in pairs if c.seller == s], inputs) for s in SELLERS
        },
        "all_links": audited(pairs, inputs),
        "slab_codes": audited([(r, c) for r, c in pairs if r.code in SLAB_CODES], inputs),
    }
    return out


def second_vintage(book, held):
    """March 18 follow-up. Later objections by request posting versus earlier snapshots."""
    from objection_ledger import tally

    end = date(2019, 3, 18)
    old = list(book.pairs(date(2018, 12, 31)))
    later = list(held.pairs(end))
    if set(book.flags) & set(held.flags):
        raise ValueError("Mixed development and held requests")
    z = old + later
    names = Counter(c.seller for r, c in z)
    return {
        "menu": len(book.flags) + sum(r.day <= end for r in held.requests.values()),
        "old": tally(old),
        "both": tally(z),
        "multi_pct": round(
            100
            * sum(n > 1 for n in Counter(r.doc for r, c in z).values())
            / len({r.doc for r, c in z}),
            6,
        ),
        "leaders": [
            [names[k], round(fsum(c.kg or 0 for r, c in z if c.seller == k) / 1000, 3)]
            for k in SELLERS
        ],
    }
