"""Falsify identification using one matched substitution of a real application.

This is a constructed pair of subsets of a possible menu. The court does not
name these sets. No weights on the unknown membership are assumed.
"""

from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date
from math import fsum

from objection_archive import SELLERS
from objection_bundle import candidates, subtotals
from objection_cadence import calendar, deadlines
from objection_casters import UNIT, compatible
from objection_csi import EXPAND, FIRST_RESPONSE, LAST_RESPONSE, RETAINED_KT, SIZE
from objection_quarters import volumes
from objection_supply import OUTPUT, US_CAP, orders

VALLEY = ("valley",)
SHARED = ("gary", "granite")
INNER = (LAST_RESPONSE, FIRST_RESPONSE)
OUTER = (FIRST_RESPONSE, LAST_RESPONSE)
YEAR = date(2019, 1, 1)
REQUEST = 1000 * RETAINED_KT
RESERVE = (US_CAP["valley"] - OUTPUT[2018]["valley"]) * UNIT


def due(reference, through=YEAR, lead=80):
    return sum(d <= through for d in deadlines(reference, 45, lead))


def contract():
    """Full monthly allowance even in partial months. Test cumulative shipments."""
    result = {}
    for lead in (56, 80, 100):
        counts = []
        for month in (7, 8, 9, 10):
            d = date(2018, month, 1)
            months = d.month - FIRST_RESPONSE.month
            cap = months * 14000
            n = due(LAST_RESPONSE, d, lead)
            need = REQUEST * n / 45
            counts.append(
                {
                    "by": str(d),
                    "parcels": n,
                    "t": round(need, 3),
                    "allowed_t": cap,
                    "gap_t": round(max(0, need - cap), 3),
                    "min_monthly_t": round(need / months, 3),
                    "max_share": round(cap / REQUEST, 9),
                }
            )
        result[str(lead)] = counts
    if result["80"][-1]["by"] != str(EXPAND):
        raise ValueError("Contract interval changed")
    return result


def witness(rows, n, target):
    """One distinct subset with the requested count and mass or None."""
    if n < 0 or target < 0:
        raise ValueError("Invalid witness")
    d = [{} for _ in range(n + 1)]
    d[0][0] = ()
    for i, w in enumerate(rows):
        if not isinstance(w, int) or w <= 0:
            raise ValueError("Invalid weight")
        for j in range(min(n, i + 1), 0, -1):
            for q, previous in d[j - 1].items():
                if w + q <= target and w + q not in d[j]:
                    d[j][w + q] = (*previous, i)
        if target in d[n]:
            break
    return d[n].get(target)


def core(book, x):
    r = x.req
    return (
        r.buyer,
        r.code,
        r.day,
        r.received,
        r.kg,
        r.origins,
        r.portions,
        r.unavailable,
        book.flags[r.doc],
        x.form.lead,
        x.form.shipments,
        x.form.manufacture,
        x.form.ocean,
    )


def precise(book, offers, x):
    r = x.req

    # In both books compare the entire extracted records except citations
    # and thickness. Use multisets so repeated objections also have to agree.
    def replies():
        for c in book.claims[r.doc]:
            o = offers.get(c.doc)
            if o is not None and o.ref != r.doc:
                raise ValueError("Docket disagreement")
            yield replace(c, doc=0), replace(o, ref=0) if o else None

    return (
        core(book, x),
        replace(r, doc=0),
        replace(x.form, dims=x.form.dims[1:]),
        frozenset(Counter(replies()).items()),
    )


def alternatives(book, offers, rows, strict):
    grouped = defaultdict(lambda: defaultdict(list))
    for x in rows:
        if x.req.origins != ("MEXICO",) or x.tonnes < 100000:
            continue
        k = precise(book, offers, x) if strict else core(book, x)
        grouped[k][x.sites].append(x)
    return [(v[SHARED][0], v[VALLEY][0]) for v in grouped.values() if v[SHARED] and v[VALLEY]]


def shape(x):
    """Do not use both versions of a possible alternative origin."""
    return (x.req.code, x.form.chem, x.form.dims)


def kt(rows):
    return [int(x.tonnes // 1000) for x in rows]


def reconstruct(first, second, n, target, part):
    for k in range(n + 1):
        one = witness(kt(first), k, part)
        if one is None:
            continue
        two = witness(kt(second), n - k, target - part)
        if two is not None:
            return [first[i] for i in one] + [second[i] for i in two]
    raise ArithmeticError("No requested witness")


def run_case(rows, targets, bracket, **kw):
    return calendar(rows, targets, call_t=REQUEST, bracket=bracket, network=True, **kw)


def menu(book, offers, rows, *, strict, switches):
    """Disjoint pairs and an attainable library of common denied applications."""
    swaps = alternatives(book, offers, rows, strict)
    if len(swaps) != switches:
        raise ValueError("Changed matched pair count")
    flex, only = map(list, zip(*swaps, strict=True))
    [reference] = [x for x in rows if x.req.doc == 5348 and x.sites == SHARED]
    fixed = [reference] + flex + only
    used = {shape(x) for x in fixed}
    if len(used) != len(fixed) or kt(flex) != kt(only):
        raise ValueError("Swaps cannot preserve counts")
    pool = {}
    for x in rows:
        if shape(x) not in used and "denied" in book.flags[x.req.doc]:
            pool.setdefault(shape(x), x)
    a, b = [[x for x in pool.values() if x.sites == s] for s in (VALLEY, SHARED)]
    n = SIZE - 1 - len(flex)
    step = sum(kt(flex))
    target = RETAINED_KT - sum(kt([reference])) - step
    reachable = subtotals(kt(a), kt(b), n, target)

    def stem(v):
        return [reference] + reconstruct(a, b, n, target, v)

    return flex, only, step, reachable, stem


def comparison(book, offers, rows, targets, scenarios, kind):
    strict = kind != "two"
    flex, only, step, reachable, build = menu(
        book, offers, rows, strict=strict, switches=1 if strict else 2
    )
    inner = due(FIRST_RESPONSE)
    outer = due(LAST_RESPONSE)
    low = min(s["inner"]["valley"]["t"] for s in scenarios.values())
    high = max(s["outer"]["valley"]["t"] for s in scenarios.values())
    gary = min(s["inner"]["gary"]["t"] for s in scenarios.values())

    def margin(q):
        if kind == "smooth":
            return min(low - q * 1000, (q + step) * 1000 - high)
        return min(RESERVE - q * 1000 * inner / 45, (q + step) * 1000 * outer / 45 - RESERVE)

    v = max(reachable, key=margin)
    if margin(v) <= 0:
        raise ValueError("One swap does not separate the tests")
    stem = build(v)
    one, two = stem + flex, stem + only
    for bundle, d in ((one, v), (two, v + step)):
        if not (
            len(bundle)
            == len({x.req.doc for x in bundle})
            == len({shape(x) for x in bundle})
            == SIZE
            and sum(kt(bundle)) == RETAINED_KT
            and sum(kt(x for x in bundle if x.sites == VALLEY)) == d
            and max(x.tonnes for x in bundle) < min(low, gary)
            and len({x.req.received for x in bundle}) == 2
            and all("denied" in book.flags[x.req.doc] for x in bundle)
        ):
            raise AssertionError("Bad constructed set")
    if Counter(core(book, x) for x in one) != Counter(core(book, x) for x in two):
        raise ValueError("Changed panel")
    matched_sellers = []
    if strict:
        if Counter(precise(book, offers, x) for x in one) != Counter(
            precise(book, offers, x) for x in two
        ):
            raise ValueError("Not identical on native projection")
        matched_sellers = sorted(c.seller for c in book.claims[flex[0].req.doc] if c.doc in offers)
    result = {
        "count": len(one),
        "same": len(stem),
        "t": REQUEST,
        "swap_t": step * 1000,
        "exact_native_sellers": matched_sellers,
        "denied": SIZE,
        "valley_t": [v * 1000, (v + step) * 1000],
        "different_stems_at_chosen_total": str(reachable[v]),
        "stems_separating": str(sum(c for q, c in reachable.items() if margin(q) > 0)),
        "max_margin_t": round(margin(v), 3),
        "max_single_t": max(x.tonnes for x in one + two),
        "lower_gary_t": gary,
        "lower_valley_t": low,
        "upper_valley_t": high,
    }
    if kind == "smooth":
        if not v * 1000 < low < high < (v + step) * 1000 or gary < REQUEST:
            raise ArithmeticError("No smooth contrast")
        result["optimized_hard_outer"] = run_case(two, targets, OUTER)
        return result
    for k, bundle, dates, rounding in [
        ("easy", one, INNER, 0),
        ("hard", two, OUTER, 0),
        ("easy_rounded", one, INNER, 0.499),
        ("hard_rounded", two, OUTER, -0.499),
    ]:
        z = run_case(bundle, targets, dates, valley_rounding=rounding)
        demand, cap = z["annual_bounds_t"]["valley"]
        if abs(z["ratio"] - cap / demand) > 1e-7 or (z["ratio"] > 1) != k.startswith("easy"):
            raise ArithmeticError("2018 Valley inequality not sharp")
        result[k] = z
    hard_t = (v + step) * 1000
    need = hard_t * outer / 45
    gap = need - RESERVE
    # Change only the costly swap. A distinct hypothetical caster route
    # is sufficient, without relaxing any other production constraint.
    support = [replace(x, sites=("gary", "valley")) for x in only]
    result.update(
        {
            "annual_gap_t": round(gap, 3),
            "threshold_nameplate_net": round(1000 * OUTPUT[2018]["valley"] + need * 1000 / UNIT, 3),
            "common_call_ceiling": round(RESERVE / need, 9),
            "min_reassign_t": round(gap * 45 / outer, 3),
            "one_fewer_by_year_suffices_for_cut": (outer - 1) * hard_t / 45 <= RESERVE,
            "extra_route_hard_inner": run_case(stem + support, targets, INNER),
            "hard_later_start": run_case(two, targets, (date(2018, 8, 1), date(2018, 8, 1))),
            "easy_56": run_case(one, targets, INNER, lead=56),
            "easy_slow_ramp": run_case(one, targets, INNER, alpha=0),
            "easy_all_year": run_case(one, targets, INNER, lead=365, parcels=1),
            "hard_all_year": run_case(two, targets, INNER, lead=365, parcels=1),
        }
    )
    return result


def investigate(book, inputs, source, scenarios):
    offers = inputs[1]
    ids = {x.req.doc for x in candidates(book, inputs)}
    native = [x for x in orders(book, inputs, "csi") if x.req.doc in ids]
    thin = [x for x in native if x.form.dims[0][0] == 200]
    cities = []
    for x in thin:
        for c in book.claims[x.req.doc]:
            o = offers.get(c.doc)
            if (
                o
                and c.seller == SELLERS[1]
                and o.ref == x.req.doc
                and o.current == "YES"
                and o.share == 1
            ):
                cities.append(o.dravosburg and "valley" not in o.plants)
    if not len(cities) == len(thin) == sum(cities):
        raise ValueError("Review the city crosswalk")
    rows = [compatible(x) for x in native if "denied" in book.flags[x.req.doc]]
    rows = [x for x in rows if x.sites in (VALLEY, SHARED)]
    targets = volumes(source)
    return {
        "thin": len(thin),
        "thin_t": fsum(x.tonnes for x in thin),
        "dravosburg": sum(cities),
        "denied_menu_two_routes": len(rows),
        "inner_parcels": due(FIRST_RESPONSE),
        "outer_parcels": due(LAST_RESPONSE),
        "contract": contract(),
        **{
            k: comparison(book, offers, rows, targets, scenarios, k)
            for k in ("one", "two", "smooth")
        },
    }
