"""Which matched reversals survive uncertainty in Mon Valley capability?"""

from collections import Counter

from objection_bundle import candidates
from objection_casters import LINES, UNIT, compatible
from objection_csi import FIRST_RESPONSE, LAST_RESPONSE, RETAINED_KT, SIZE
from objection_exchange import INNER, OUTER, SHARED, VALLEY, core, due, kt, menu, run_case, shape
from objection_quarters import volumes
from objection_supply import OUTPUT, US_CAP, orders

BASE_T = OUTPUT[2018]["valley"] * UNIT
MIN_T = sum(line[-1] for line in LINES["valley"]) * 1000
MAX_T = (US_CAP["valley"] + 50) * UNIT
ERR_T = 0.5 * UNIT
BUFFER_T = 250


def cover(attainable, step, *, lo=MIN_T, hi=MAX_T):
    """Cover a continuum with intervals. Constant menus inside each interval.

    Allow either sign of a 500-net-ton rounding error and a further 250t
    margin. Covering with few intervals has no statistical interpretation.
    """
    if not BASE_T < lo <= hi or step <= 0:
        raise ValueError("Invalid range")
    position = lo
    result = []
    while position < hi:
        ok = [
            v
            for v in attainable
            if v * 1000 * due(FIRST_RESPONSE) / 45 + ERR_T + BUFFER_T <= position - BASE_T
        ]
        if not ok:
            break
        v = max(ok)
        end = min(hi, BASE_T + (v + step) * 1000 * due(LAST_RESPONSE) / 45 - ERR_T - BUFFER_T)
        if end <= position:
            break
        result.append((position, end, v))
        position = end
    return result


def test_interval(book, targets, flex, only, build, lo, hi, v):
    common = build(v)
    easy, hard = common + flex, common + only
    keys = [Counter(core(book, x) for x in bundle) for bundle in (easy, hard)]
    if keys[0] != keys[1]:
        raise ArithmeticError("Buyer panel changed")
    for bundle in (easy, hard):
        if not (
            len(bundle)
            == len({shape(x) for x in bundle})
            == len({x.req.doc for x in bundle})
            == SIZE
            and sum(kt(bundle)) == RETAINED_KT
            and len({x.req.received for x in bundle}) == 2
        ):
            raise ArithmeticError("Not a court-sized set")
    q = [sum(kt(x for x in bundle if x.sites == VALLEY)) * 1000 for bundle in (easy, hard)]
    # A solution of the easy case also dominates every hard single, since
    # both sites' separate class volumes exceed the largest individual call.
    largest = max(x.tonnes for x in hard + easy)
    if q[0] != v * 1000 or min(q[0], RETAINED_KT * 1000 - q[0]) < largest:
        raise ArithmeticError("Single-call check")
    small = [
        run_case(easy, targets, INNER, valley_gross_t=lo, valley_rounding=e, alpha=0)
        for e in (-0.5, 0.5)
    ]
    big = run_case(hard, targets, OUTER, valley_gross_t=hi, valley_rounding=-0.5)
    first = lo - BASE_T - ERR_T - q[0] * due(FIRST_RESPONSE) / 45
    last = q[1] * due(LAST_RESPONSE) / 45 - hi + BASE_T - ERR_T
    if (
        min(z["ratio"] for z in small) < 1
        or big["ratio"] >= 1
        or min(first, last) < BUFFER_T - 0.001
        or abs(big["annual_bounds_t"]["valley"][0] - big["annual_bounds_t"]["valley"][1] - last)
        > 0.002
    ):
        raise ArithmeticError("Interval failed")
    return {
        "cap_t": [round(lo, 6), round(hi, 6)],
        "valley_t": q,
        "largest_t": largest,
        "pending": sum("pending" in book.flags[x.req.doc] for x in hard),
        "easy_inner_ratios": [s["ratio"] for s in small],
        "hard_outer_ratio": big["ratio"],
        "margin_t": [round(first, 3), round(last, 3)],
        "max_flow_error_t": max(s["flow_gap_t"] for s in [big, *small]),
        "max_residual": max(s["residual"] for s in [big, *small]),
    }


def investigate(book, inputs, source):
    ids = {x.req.doc for x in candidates(book, inputs)}
    merged = [compatible(x) for x in orders(book, inputs, "csi") if x.req.doc in ids]
    eligible = [x for x in merged if x.sites in {VALLEY, SHARED}]
    targets = volumes(source)
    out = {
        "output_t": BASE_T,
        "allowed_output_error_t": ERR_T,
        "range_t": [MIN_T, MAX_T],
        "raw_nameplate_t": US_CAP["valley"] * UNIT,
    }
    for n in (1, 2, 4):
        rows = eligible if n == 4 else [x for x in eligible if "denied" in book.flags[x.req.doc]]
        flex, only, step, counts, build = menu(book, inputs[1], rows, strict=n == 1, switches=n)
        spans = cover(counts, step)
        if not spans or (n > 1 and spans[-1][1] != MAX_T):
            raise ArithmeticError("Uncovered interval")
        z = [test_interval(book, targets, flex, only, build, *s) for s in spans]
        out[str(n)] = {
            "count": n,
            "changed_t": step * 1000,
            "ranges": z,
            "whole": spans[-1][1] == MAX_T,
            "matched_counts": [str(counts[v]) for lo, hi, v in spans],
        }
        if n == 1:
            stem = build(550)
            out["central_easy_at_caster"] = run_case(
                stem + flex, targets, OUTER, valley_gross_t=MIN_T
            )
            out["central_hard_at_high"] = run_case(
                stem + only, targets, OUTER, valley_gross_t=MAX_T
            )
    return out
