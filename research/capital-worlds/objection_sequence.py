"""Identical request set, annual calls and import months, opposite answers.

The national duty envelope is adversarial. An assigned call is a stress case,
never an estimate that these were the applicant's actual imports or sizes.
"""

from collections import Counter, defaultdict
from datetime import date, timedelta
from math import fsum

from objection_bundle import candidates
from objection_cargo import CSI_CODES, FILL, date_range, interval, program
from objection_casters import compatible
from objection_csi import RETAINED_KT, SIZE
from objection_exchange import RESERVE, SHARED, VALLEY, kt, shape, witness
from objection_flow import Lot, compress, frontier
from objection_quarters import volumes
from objection_reserve import operations
from objection_supply import orders

ALLOY = "7224900055"
PLAIN = "7207120050"


def distributed(cells):
    table = Counter()
    ports = Counter()
    total2018 = Counter()
    for ym, rows in sorted(cells.items()):
        if interval(ym, 80, False, True) is None:
            continue
        for (h, o, e, _u, p, _unknown), v in rows.items():
            if h in CSI_CODES and v[4] and v[7]:
                if p != "69" or o not in {"MEXICO", "JAPAN"}:
                    raise ValueError("Rate disagreement")
                table[ym, o, h] += v[4] / 1000
                ports[e] += v[4] / 1000
                if ym < 1901 and o == "MEXICO":
                    total2018[e] += v[4] / 1000
    return table, ports, total2018


def matching(book, inputs, table):
    """Construct a common denied docket menu before assigning the months.

    Keep both receipt dates and the representative filing. Use at most one
    candidate per set of chemical and dimension fields, across origins.
    """
    ids = {x.req.doc for x in candidates(book, inputs)}
    subset = [
        compatible(x)
        for x in orders(book, inputs, "csi")
        if x.req.doc in ids and "denied" in book.flags[x.req.doc]
    ]
    unique = {}
    for x in sorted(
        subset, key=lambda x: (x.req.doc != 5348, x.req.origins != ("MEXICO",), x.req.doc)
    ):
        if x.sites in (VALLEY, SHARED):
            unique.setdefault(shape(x), x)
    rows = list(unique.values())
    [rep] = [x for x in rows if x.req.doc == 5348]
    forced = [rep]
    # Keep enough face mass in each Mexican class to cover even the most
    # concentrated assignments below. Nothing requires exercising all lines.
    for h, s, need in [(PLAIN, VALLEY, 150000), (ALLOY, VALLEY, 337000), (ALLOY, SHARED, 125000)]:
        options = [
            x for x in rows if x.req.origins == ("MEXICO",) and x.req.code == h and x.sites == s
        ]
        for x in sorted(options, key=lambda x: (-x.tonnes, x.req.doc)):
            forced.append(x)
            need -= x.tonnes
            if need <= 0:
                break
        if need > 0:
            raise ArithmeticError("Insufficient class")
    docs = {x.req.doc for x in forced}
    pool = [x for x in rows if x.req.doc not in docs]
    chosen = witness(kt(pool), SIZE - len(forced), RETAINED_KT - sum(kt(forced)))
    if not chosen:
        raise ValueError("Need another completion")
    retained = forced + [pool[i] for i in chosen]
    if not (
        len(retained) == len({shape(x) for x in retained}) == SIZE
        and sum(kt(retained)) == RETAINED_KT
        and len({x.req.received for x in retained}) == 2
    ):
        raise ValueError("Missing matched composition")
    capacity = Counter()
    for x in retained:
        capacity[x.req.origins[0], x.req.code, x.sites] += x.tonnes
    totals = Counter()
    for (_ym, o, h), q in table.items():
        totals[o, h, VALLEY if o == "MEXICO" else SHARED] += q
    if (
        any(capacity[k] < q for k, q in totals.items())
        or capacity["MEXICO", ALLOY, SHARED] < 125000
    ):
        raise ValueError("Capacity mismatch")
    return capacity


def assign(table, move, early):
    """Use the shared alloy first or last. Hold every monthly import cell."""
    if move < 0:
        raise ValueError("Bad move")
    assigned = {}
    for (ym, o, h), volume in sorted(table.items(), reverse=not early):
        if volume <= 0:
            raise ValueError("Empty month")
        if o == "JAPAN":
            assigned[ym, o, h, SHARED] = volume
            continue
        if o != "MEXICO":
            raise ValueError("Bad origin")
        amount = min(volume, move) if h == ALLOY else 0.0
        if amount:
            assigned[ym, o, h, SHARED] = amount
            move -= amount
        if volume > amount:
            assigned[ym, o, h, VALLEY] = volume - amount
    if move > 1e-6:
        raise ValueError("Not enough alloy")
    return assigned


def margins(charges):
    by_month = Counter()
    by_class = Counter()
    for (ym, o, h, sites), q in charges.items():
        by_month[ym, o, h] += q
        by_class[o, h, sites] += q
    return tuple({k: round(q, 6) for k, q in d.items()} for d in (by_month, by_class))


def schedules(assignment, *, day=None, inside=False):
    jobs = defaultdict(float)
    for (ym, _o, _h, sites), q in assignment.items():
        if day is None:
            start, end = interval(ym, 80, inside, True)
        else:
            a, _ = date_range(ym)
            end = a.replace(day=day)
            start = end - timedelta(days=80)
        jobs[start, end, sites] += q
    return [Lot(*k, v) for k, v in sorted(jobs.items())]


def contrast(table, capacity, targets, smooth, move, *, days=False):
    easy, hard = [assign(table, move, f) for f in (True, False)]
    month, by_class = margins(easy)
    if margins(hard) != (month, by_class) or month != {k: round(q, 6) for k, q in table.items()}:
        raise ArithmeticError("Annual or monthly marginals changed")
    if any(capacity[k] < q for k, q in by_class.items()):
        raise ArithmeticError("Exceeds submitted quantity")
    # Within each class use the same proportional split across dossiers in
    # both cases. It preserves each docket's annual quantity by construction.
    result = {
        "t": round(fsum(month.values()), 3),
        "shared_alloy_t": move,
        "active_classes": len(by_class),
        "monthly_cells": len(month),
    }
    for name, choice, inside in (("early_inner", easy, True), ("late_outer", hard, False)):
        result[name] = program(schedules(choice, inside=inside), targets, fixed=smooth)
    if days:
        values = []
        for day in range(2, 29):
            ratios = [
                frontier(compress(schedules(c, day=day), smooth))["ratio"] for c in (easy, hard)
            ]
            values.append(ratios)
        result["day_2_to_28"] = [
            [round(min(seq), 9), round(max(seq), 9)] for seq in zip(*values, strict=True)
        ]
    return result


def investigate(book, inputs, source, cells):
    table, ports, late = distributed(cells)
    caps = matching(book, inputs, table)
    targets = volumes(source)
    smooth, _ = operations(targets)
    result = {
        "entry_t": {k: round(q, 3) for k, q in ports.items()},
        "mexico_2018_t": {k: round(q, 3) for k, q in late.items()},
        "without_mobile_rest_t": round(fsum(v for k, v in ports.items() if k != "19"), 3),
        "matched_requests": SIZE,
        "matched_t": RETAINED_KT * 1000,
        "all": contrast(table, caps, targets, smooth, 100000.0, days=True),
        "without_may": contrast(
            {k: q for k, q in table.items() if k[0] != FILL}, caps, targets, smooth, 100000.0
        ),
        "larger": contrast(table, caps, targets, smooth, 125000.0),
    }
    limits = {}
    for name, inside in (("inner", True), ("outer", False)):
        jobs = schedules(assign(table, 0, False), inside=inside)
        due = fsum(x.demand for x in jobs if x.plants == VALLEY and x.end <= date(2019, 1, 1))
        gap = due - RESERVE
        checked = program(schedules(assign(table, gap, True), inside=inside), targets)
        if abs(checked["ratio"] - 1) > 1e-7 or gap <= 0:
            raise ArithmeticError("Unattained cut")
        limits[name] = {"due_t": round(due, 3), "min_shared_t": round(gap, 3), "test": checked}
    result["necessary_move"] = limits
    return result
