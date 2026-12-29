"""Production witnesses for an unknown menu, on a common historical schedule.

Question one asks which discrete sets at the retained face value can be served
under a physical reading. Question two asks about *any* call consistent with
a customs upper bound, with mix and objection timing chosen against supply.
"""

from dataclasses import replace
from datetime import date
from itertools import product
from math import fsum

from objection_bundle import candidates, early, late
from objection_cadence import deadlines
from objection_casters import UNIT, capacity, ramp
from objection_csi import EXPAND, FIRST_RESPONSE, LAST_RESPONSE
from objection_flow import ATOL, Lot, Network, compress, frontier
from objection_quarters import volumes
from objection_supply import available, orders
from objection_witness import smooth

SITES = ("granite", "valley", "gary")
LANES = (("granite",), ("valley",), ("gary", "granite"))


def operations(targets, alpha=1, a_kt=1300):
    """Two readings of A. Keep the 1,500k B rate. Change A in both years."""
    if a_kt not in {1200, 1300} or not 0 <= alpha <= 1:
        raise ValueError("Unsupported capacities")
    raw, delta = ramp([])
    altered = []
    for s, a, b, v in raw:
        if s == "granite":
            step = (b - a).days / 365
            if a.year == 2019 or a >= date(2018, 11, 1):
                v = (1500 + a_kt) * step
        altered.append((s, a, b, v))
    change = [
        dv * a_kt / 1300 if s == "granite" and a == date(2018, 10, 1) else dv
        for (s, a, b, w), dv in zip(raw, delta, strict=True)
    ]
    slots = capacity(altered, change, alpha)
    rates, diagnostics = smooth(targets, slots=slots)
    return rates, {
        "max_fit_residual_kt": max(v["reported_gap_kt"] for v in diagnostics.values()),
        "granite_t": {
            str(y): round(available(("granite",), date(y, 1, 1), date(y + 1, 1, 1), rates), 3)
            for y in (2018, 2019)
        },
        "granite_gross_t": {
            str(y): round(
                fsum(w * UNIT for s, a, b, w in slots if s == "granite" and a.year == y), 3
            )
            for y in (2018, 2019)
        },
    }


def prefix(rates, release, due, sites=SITES):
    """Exact ceiling at one site when all release and parcel dates coincide.

    Earlier demand has priority. For parcel j of n, at least j/n must have
    been produced. Check each prefix against max flow for a one-tonne job.
    """
    if not due or any(a >= b for a, b in zip([release] + due[:-1], due, strict=True)):
        raise ValueError("Need strictly ordered dates")
    out = {}
    for s in sites:
        ceiling, j = min(
            (float(available((s,), release, t, rates)) * len(due) / k, k)
            for k, t in enumerate(due, 1)
        )
        jobs = [Lot(release, t, (s,), 1 / len(due)) for t in due]
        check = frontier(compress(jobs, rates))
        if abs(check["ratio"] - ceiling) > ATOL:
            raise ArithmeticError("Prefix and network disagree")
        out[s] = {"t": round(ceiling, 4), "parcel": j, "before": str(due[j - 1])}
    return out


def limits(rates, lead=80, transit=0):
    def bound(a, b):
        return prefix(rates, a, deadlines(b, 45, lead, transit))

    return {
        "inner": bound(LAST_RESPONSE, FIRST_RESPONSE),
        "outer": bound(FIRST_RESPONSE, LAST_RESPONSE),
    }


def split_months(rates):
    """No segment may spend the capacity allocation of a different month."""
    for r in rates:
        a = r.start
        while a < r.end:
            b = min(r.end, date(a.year + (a.month == 12), a.month % 12 + 1, 1))
            yield replace(r, start=a, end=b)
            a = b


def shared(lots, rates, monthly):
    """Additional merchant ceiling across all sites, by month of production.

    Source -> dated demand -> compatible site interval -> month -> sink.
    Check primal conservation, arc bounds and equality to the residual cut.
    """
    if monthly is not None and monthly < 0:
        raise ValueError("Negative monthly capacity")
    p = compress(lots, split_months(rates))
    total = fsum(v.demand for v in p.lots)
    months = sorted({a.replace(day=1) for s, a, b in p.slots})
    nj, ns = len(p.lots), len(p.slots)
    sink = 1 + nj + ns + len(months)
    g = Network(sink + 1)
    arcs = []

    def add(i, j, u):
        u = float(u)
        arcs.append((i, j, u, g.add(i, j, u)))

    for i, lot in enumerate(p.lots, 1):
        add(0, i, lot.demand)
        for k in p.adjacency[i - 1]:
            add(i, nj + k + 1, total + 1)
    for j, ((_s, a, _b), q) in enumerate(zip(p.slots, p.caps, strict=True)):
        add(nj + j + 1, nj + ns + 1 + months.index(a.replace(day=1)), q)
    for k, d in enumerate(months):
        add(nj + ns + 1 + k, sink, monthly if monthly is not None and d < EXPAND else total + 1)
    depth = g.augment()
    net = [0.0] * (sink + 1)
    err = 0.0
    for i, j, cap, e in arcs:
        f = g.sent(e)
        net[i] -= f
        net[j] += f
        err = max(err, -f, f - cap)
    score = net[-1]
    cut = fsum(u for i, j, u, e in arcs if depth[i] >= 0 > depth[j])
    err = max(
        err, max(abs(v) for v in net[1:-1]), abs(score + net[0]), abs(score - cut), score - total
    )
    if err > ATOL:
        raise ArithmeticError("Unsupported monthly allocation")
    return float(score), float(err)


def corners(japan, mexico):
    """Four full-demand extreme points suffice by convexity and free disposal."""
    if not japan > 0 or not mexico > 0:
        raise ValueError("Require two positive envelopes")
    for j, m in product((0, 1), repeat=2):
        yield (j * japan, m * mexico, (1 - j) * japan + (1 - m) * mexico)


def rectangle(rates, envelope, *, monthly=None, lead=80, transit=0, usable=1.0):
    """Latest release / earliest deadlines. Failure here need not reject actual timing."""
    if not 0 < usable <= 1:
        raise ValueError("Unknown yield")
    supply = [replace(r, per_day=r.per_day * usable) for r in rates]
    due = deadlines(FIRST_RESPONSE, 45, lead, transit)
    total = fsum(envelope.values())
    gaps = []
    errors = []
    for case in corners(envelope["JAPAN"], envelope["MEXICO"]):
        lots = [
            Lot(LAST_RESPONSE, t, sites, tonnes / 45)
            for sites, tonnes in zip(LANES, case, strict=True)
            if tonnes
            for t in due
        ]
        served, err = shared(lots, supply, monthly)
        gaps.append(max(0.0, total - served))
        errors.append(err)
    return {
        "t": round(total, 3),
        "monthly_t": monthly,
        "usable": usable,
        "lead": lead,
        "transit": transit,
        "guaranteed": max(gaps) <= ATOL,
        "max_error_t": round(max(errors), 10),
        "largest_gap_t": round(max(gaps), 3),
    }


def tests(rates, harbor):
    full = harbor["two_years"]["by_origin_la_t"]
    paid = harbor["two_years"]["by_origin_la_duty_t"]
    west = harbor["two_years"]["by_origin_west_broad_t"]
    shorter = harbor["outer_months"]["by_origin_la_t"]
    return {
        "la": rectangle(rates, full),
        "la_90pct": rectangle(rates, full, usable=0.90),
        "la_80pct": rectangle(rates, full, usable=0.80),
        "la_56days": rectangle(rates, full, lead=56),
        "la_transit_20": rectangle(rates, full, transit=20),
        "la_14k": rectangle(rates, full, monthly=14000),
        "la_9k": rectangle(rates, full, monthly=9000),
        "la_months_9k": rectangle(rates, shorter, monthly=9000),
        "la_duty_9k": rectangle(rates, paid, monthly=9000),
        "la_duty_9k_half": rectangle(rates, paid, monthly=9000, usable=0.5),
        "west": rectangle(rates, west),
    }


def investigate(book, inputs, source, episodes, harbor):
    menu = candidates(book, inputs)
    matched = orders(book, inputs, "csi")
    targets = volumes(source)
    scenarios = {}
    ua = harbor["early"]
    envelope = ua["two_years"]["by_origin_la_t"]
    for key, alpha, a in [
        ("site", 1, 1300),
        ("letter", 1, 1200),
        ("mid", 0.5, 1300),
        ("late", 0, 1300),
        ("late_letter", 0, 1200),
    ]:
        rates, meta = operations(targets, alpha, a)
        b = limits(rates)
        controls = (
            tests(rates, ua)
            if key in {"site", "late_letter"}
            else {"la": rectangle(rates, envelope)}
        )
        lo = b["inner"]
        fraction = max(
            envelope["JAPAN"] / lo["granite"]["t"],
            envelope["MEXICO"] / lo["valley"]["t"],
            sum(envelope.values()) / lo["gary"]["t"],
        )
        if (fraction <= 1) != controls["la"]["guaranteed"]:
            raise ArithmeticError("Rectangle verification")
        scenarios[key] = {**meta, **b, "min_usable_la": round(fraction, 9), "corners": controls}
    return {
        "customs": harbor,
        "production": scenarios,
        "candidates": early(menu, scenarios, matched),
        "late_candidates": late(episodes),
    }
