"""What can be reconciled to the litigated California Steel episode?

The public opinion identifies the aggregate and date ranges of a retained subset.
It does not enumerate those filings. A possible menu is not a row crosswalk.
"""

from datetime import date, timedelta
from math import fsum

from objection_forms import CSI
from objection_inputs import us_date
from objection_ledger import count, disposition, groups
from objection_quarters import timing_limits, volumes
from objection_supply import orders

START = date(2018, 4, 29)
LAST = date(2018, 7, 2)
RETAINED_END = date(2018, 5, 8)
RETAINED_KT = 1373
SIZE = 31
FIRST_RESPONSE = date(2018, 6, 14)
LAST_RESPONSE = date(2018, 7, 5)
EXPAND = date(2018, 10, 1)


def reach(weights, n, target):
    """Bit k in row j means j distinct filings can have exactly k kilotonnes."""
    bits = [1] + [0] * n
    mask = (1 << (target + 1)) - 1
    for w in weights:
        if not isinstance(w, int) or w < 0:
            raise ValueError("Integer weights required")
        if w <= target:
            for i in range(n, 0, -1):
                bits[i] |= (bits[i - 1] << w) & mask
    return bits


def compatible_range(a, b, n, target):
    """Sharp subtotal and cardinality ranges for a inside any exact subset."""
    aa = reach(a, n, target)
    bb = reach(b, n, target)
    attainable = []
    for k in range(n + 1):
        if not aa[k] or not bb[n - k]:
            continue
        for x in range(target + 1):
            if (aa[k] >> x) & 1 and (bb[n - k] >> (target - x)) & 1:
                attainable.append((k, x))
    if not attainable:
        return None
    sizes, weights = zip(*attainable, strict=True)
    return {
        "distinct_totals": len(set(weights)),
        "count_range": [min(sizes), max(sizes)],
        "kt_range": [min(weights), max(weights)],
    }


def subset_check(book, items, matched_ids):
    tests = {
        "origin_japan": lambda x: x.req.origins[0] == "JAPAN",
        "origin_brazil": lambda x: x.req.origins[0] == "BRAZIL",
        "nominal_215": lambda x: x.form.dims[0][0] == 215,
        "read_matched": lambda x: x.req.doc in matched_ids,
        "production": lambda x: disposition(book.flags[x.req.doc]) == "denied_production",
        "incomplete": lambda x: disposition(book.flags[x.req.doc]) == "denied_incomplete",
    }
    if any(x.tonnes % 1000 or x.tonnes <= 0 for x in items):
        raise ValueError("Unexpected CSI quantity granularity")
    out = {"candidate": count(x.req for x in items)}
    for k, test in tests.items():
        a, b = [], []
        for x in items:
            (a if test(x) else b).append(int(x.tonnes // 1000))
        out[k] = compatible_range(a, b, SIZE, RETAINED_KT)
    return out


def early_service(days, monthly_cap=14_000):
    """A generous calendar-month cap under one reading of the surrebuttal.

    Allow any mix, contracts included, all partial months at full tonnage, no
    transit loss and no competing orders. Joining all 31 start windows gives
    an upper bound for any admissible bundle, never a delivery prediction.
    """
    if days <= 0 or LAST_RESPONSE + timedelta(days=days) >= EXPAND:
        raise ValueError("Outside the alleged pre-expansion interval")
    last = LAST_RESPONSE + timedelta(days=days)
    months = 1 + last.month - FIRST_RESPONSE.month
    cap = monthly_cap * months
    quantity = RETAINED_KT * 1000
    return {
        "last": str(last),
        "months": months,
        "available_at_most_t": cap,
        "uniform_call_t": round(quantity * days / 365, 3),
        "uniform_gap_t": round(max(0, quantity * days / 365 - cap), 3),
        "uniform_annual_share_limit": round(cap * 365 / (days * quantity), 8),
        "max_immediate_fraction": round(cap / quantity, 8),
        "max_monthly_release_for_uniform_call_needed_t": round(quantity * days / (365 * months), 3),
        "first_equal_parcel_t": round(quantity / 45, 3),
        "first_equal_parcel_min_monthly_t": round(quantity / (45 * months), 3),
        "first_equal_parcel_exceeds_ceiling": quantity / 45 > cap,
    }


def hearing(book, inputs, source):
    broad = orders(book, inputs, "bulk")
    us_orders = [x for x in orders(book, inputs, "bulk_us") if x.req.buyer == CSI]
    menu = [x for x in broad if x.req.buyer == CSI]
    ids = {x.req.doc for x in orders(book, inputs, "csi")}
    if any(x.form.shipments != 45 or x.form.lead != 80 for x in menu):
        raise ValueError("Mixed lead times in the CSI cohort")
    all_csi = [r for r in book.requests.values() if r.buyer == CSI]
    if len(all_csi) != len(menu):
        raise ValueError("Missing affirmative route")
    during = [x for x in menu if START <= us_date(x.req.received) <= LAST]
    possible = [x for x in during if "BRAZIL" not in x.req.origins]
    possible_ids = {v.req.doc for v in possible}
    possible_us = [x for x in us_orders if x.req.doc in possible_ids]
    earlier = [x for x in during if us_date(x.req.received) <= RETAINED_END]
    narrow = [x for x in earlier if "BRAZIL" not in x.req.origins]
    if (
        len(possible) != 170
        or len(possible_us) != len(possible)
        or not any(x.req.doc == 5348 for x in possible)
        or min(us_date(x.req.received) for x in possible) != START
        or max(us_date(x.req.received) for x in possible) != LAST
    ):
        raise ValueError("Possible court cohort changed")
    targets = volumes(source)
    return {
        "menu": count(all_csi),
        "all_us_current": count(x.req for x in us_orders),
        "in_court_dates": count(x.req for x in during),
        "origins": {
            k: {
                **count(x.req for x in v),
                "receipt_days": len({x.req.received for x in v}),
                "annual_history_t": round(fsum(x.form.past for x in v) / 1000, 3),
                "denied_untyped": count(
                    x.req for x in v if disposition(book.flags[x.req.doc]) == "denied_untyped"
                ),
            }
            for k, v in groups(menu, lambda x: x.req.origins[0]).items()
        },
        "candidate_no_brazil": count(x.req for x in possible),
        "candidate_read_matched": count(x.req for x in possible if x.req.doc in ids),
        "candidate_timing_all_four": timing_limits(possible_us, targets),
        "candidate_timing_read_only": timing_limits(
            [x for x in orders(book, inputs, "csi") if x.req.doc in possible_ids],
            targets,
        ),
        "retained_assumed_dates": subset_check(book, earlier, ids),
        "retained_no_brazil": subset_check(book, narrow, ids),
        "contract_caps": {
            str(day): {str(cap): early_service(day, cap) for cap in (9000, 14000)}
            for day in (56, 80)
        },
    }
