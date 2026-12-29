"""Post-discovery independent challenge using a later industry caster directory.

Shipping on June 13 is evidence of the restart, not that either blast furnace
immediately reached a given run rate. Parameterize the two ramp intervals and
verify both the schedule LP and a separate dispatch under its inferred budget.
"""

from collections import defaultdict
from dataclasses import replace
from datetime import date
from math import fsum

from objection_flow import allocate, compress, frontier
from objection_geometry import allowances
from objection_inputs import us_date
from objection_primal import direct
from objection_quarters import Ledger, production, segments, volumes
from objection_supply import CSI_TOTAL, NET, OUTPUT, US, orders, resize
from objection_witness import cover_rates, smooth, summary, switch

# AIST 2021 directory p. 174. Thickness, width range in mm, stated capacity
# in thousands of metric tonnes. Lines can share a steelmaking constraint.
LINES = {
    "gary": ((230, 914, 2006, 1742), (230, 1168, 2388, 3339), (230, 813, 2642, 1906)),
    "granite": ((220, 889, 2210, 1814), (220, 890, 2032, 1307)),
    "lakes": ((244, 762, 2515, 1996), (244, 610, 1930, 2541)),
    "valley": ((203, 710, 1675, 2541),),
}
EPD = {"gary": 9 * 25.4, "granite": 8.75 * 25.4, "valley": 8 * 25.4}
SHIP = date(2018, 6, 13)
A_TARGET = date(2018, 10, 1)
UNIT = 1000 * NET  # metric tonnes per thousand net tons


def compatible(item, *, source="directory", width=True, extra=0, explicit=False):
    if source not in {"directory", "epd", "filing"} or extra < 0:
        raise ValueError("Bad geometry assumption")
    t, w = allowances(item.form)
    (h0, h1), (_, length), (w0, w1) = item.form.dims
    if h0 != h1 or w0 != w1 or length > 480 * 25.4:
        raise ValueError("Unexpected CSI shape")
    eligible = []
    for s in US:
        if explicit and s not in item.sites:
            continue
        for gauge, lo, hi, _ in LINES[s]:
            if source != "directory":
                gauge = EPD.get(s, gauge)
                if source == "filing" and s == "gary":
                    gauge = 9.11 * 25.4
            if abs(h0 - gauge) > t + extra + 1e-8:
                continue
            if width and (w0 + w < lo or w0 - w > hi):
                continue
            eligible.append(s)
            break
    return replace(item, sites=tuple(eligible))


def ramp(lots, *, early=SHIP):
    """Return late (base) capacity plus alpha times potential transition capacity.

    Granite starts with zero. After start B add 1.5m net tons/year. After
    start A add 1.3m. Alpha=0 gives the original conservative effective dates.
    """
    july, nov = date(2018, 7, 1), date(2018, 11, 1)
    if early > july or early < date(2018, 6, 1):
        raise ValueError("Unexpected B restart month")
    slots = segments(lots)
    base = [x for x in slots if not (x[0] == "granite" and x[1].year == 2018)]
    bounds = sorted(
        {early, july, A_TARGET, nov, date(2019, 1, 1)}
        | {u for q in lots for u in (q.start, q.end) if early < u < date(2019, 1, 1)}
    )
    for a, b in zip(bounds[:-1], bounds[1:], strict=True):
        initial = 0 if a < july else 1500 if a < nov else 2800
        base.append(("granite", a, b, initial * (b - a).days / 365))
    base.sort()
    gain = []
    for s, a, b, _v in base:
        value = 0
        if s == "granite" and a.year == 2018:
            value = (1500 if a < july else 1300 if A_TARGET <= a < nov else 0) * (b - a).days / 365
        gain.append(value)
    return base, gain


def capacity(slots, delta, alpha):
    return [
        (s, a, b, v + alpha * add)
        for (s, a, b, v), add in zip(slots, delta, strict=True)
        if v + alpha * add > 0
    ]


def collapse(items, lag):
    """One aggregate per actual window/site set. Preserve the total face cap."""
    combined = defaultdict(float)
    for x in items:
        j = x.lots(shift=lag)[0]
        combined[j.start, j.end, j.plants] += j.demand
    from objection_flow import Lot

    return [Lot(*key, t) for key, t in sorted(combined.items())]


def program(items, targets, *, alpha=None, usable=1.0, lag=30, early=SHIP, kind="proportional"):
    """Scale demand, minimize transition use, maximize volume or minimize mix change.

    Background output and demand dispatch are co-optimized. The solver's
    primal and dual are checked. A max-flow solution rechecks the inferred
    schedule and its cut. Capacity is never double-counted across gauges.
    """
    import numpy as np

    find_ramp = alpha is None
    if kind not in ("proportional", "mix", "move") or (find_ramp and kind != "proportional"):
        raise ValueError("Unknown optimization")
    if not (0 < usable <= 1 and (find_ramp or 0 <= alpha <= 1)):
        raise ValueError("Unknown operating range")
    jobs = collapse(items, lag)
    slots, delta = ramp(jobs, early=early)
    ledger = production(capacity(slots, delta, 1), targets)
    n = len(slots)
    sites = np.array([s for s, a, b, v in slots])
    edges = [
        (i, j)
        for i, q in enumerate(jobs)
        for j, (s, a, b, v) in enumerate(slots)
        if s in q.plants and a >= q.start and b <= q.end
    ]
    k = len(jobs)
    # background, alpha, demand factor, eligible assignments, optional positive changes
    start = n + 2
    pos = start + len(edges)
    end = pos + (k if kind == "move" else 0)
    eq = np.pad(ledger.eq, ((0, 0), (0, end - n)))
    le = np.pad(ledger.limits, ((0, 0), (0, end - n)))
    cap = np.zeros((n, end))
    cap[:, :n] = np.eye(n) * usable
    cap[:, n] = -np.array(delta) * usable
    base = np.array([v for s, a, b, v in slots]) * usable
    dispatch = np.zeros((k, end))
    for j, (i, w) in enumerate(edges, start):
        cap[w, j] = 1
        dispatch[i, j] = 1
    upper = fsum(q.demand for q in jobs) / UNIT
    target = CSI_TOTAL / UNIT
    if upper < target:
        raise ValueError("Demand exceeds filings")
    face = np.array([q.demand / UNIT for q in jobs])
    want = face * target / upper
    bounds = (
        ledger.bounds
        + [(0.0, 1.0) if find_ramp else (alpha, alpha), (1.0, 1.0) if find_ramp else (0.0, 100.0)]
        + [(0.0, upper)] * (end - start)
    )
    c = np.zeros(end)
    eq_b, le_b = ledger.target, np.r_[ledger.rhs, base]
    le = np.vstack([le, cap])
    if kind == "proportional":
        block = dispatch.copy()
        block[:, n + 1] = -want
        eq = np.vstack([eq, block])
        eq_b = np.r_[eq_b, np.zeros(k)]
        if find_ramp:
            c[n] = 1
        else:
            c[n + 1] = -1
    else:
        le = np.vstack([le, dispatch])
        le_b = np.r_[le_b, face]
        if kind == "mix":
            c = -dispatch.sum(axis=0)
        else:
            excess = dispatch.copy()
            excess[:, pos:] = -np.eye(k)
            le = np.vstack([le, excess])
            le_b = np.r_[le_b, want]
            eq = np.vstack([eq, dispatch.sum(axis=0)])
            eq_b = np.r_[eq_b, target]
            c[pos:] = 1
    prob = Ledger(eq, eq_b, le, le_b, bounds)
    sol = prob.solve(c)
    fraction = float(sol[n])
    active = [(s, a, b, v + fraction * d) for (s, a, b, v), d in zip(slots, delta, strict=True)]
    rates = cover_rates(active, sol[:n], usable)
    # Distinct forward checks at the full face, pro rata and altered composition.
    network = compress(jobs, rates)
    opt = frontier(network)
    ratio = opt["ratio"] * upper / target
    maximum = allocate(network).served
    given = allocate(network, target / upper)
    err = max(prob.err, opt["gap"] / UNIT)
    if kind == "proportional":
        err = max(err, abs(ratio - sol[n + 1]) if not find_ramp else max(0, 1 - ratio))
    elif kind == "mix":
        err = max(err, abs(maximum / UNIT + c @ sol))
    else:
        err = max(err, abs(target - given.served / UNIT - c @ sol))
    if err > 1e-6:
        raise ArithmeticError("Independent dispatch failed")
    return {
        "transition": round(fraction, 9),
        "common_ratio": round(float(ratio), 9),
        "max_t": round(float(maximum), 3),
        "change_t": round(float(c @ sol) * UNIT, 3) if kind == "move" else None,
        "certificate_t": [
            round(float(opt["cut_t"]), 3),
            round(float(opt["cut_demand_t"]) * target / upper, 3),
        ],
        "transition_background_t": round(float(sol[:n][np.array(delta) > 0].sum()) * UNIT, 3),
        "background_granite_t": round(float(sol[:n][sites == "granite"].sum()) * UNIT, 3),
        "residual": round(float(err), 11),
        "variables": end,
    }


def run_case(items, targets, *, usable=1.0, early=SHIP, lag=30, extended=False):
    args = {"usable": usable, "lag": lag, "early": early}
    lo, hi = (program(items, targets, alpha=f, **args) for f in (0, 1))
    if lo["common_ratio"] > hi["common_ratio"] + 1e-8:
        raise ArithmeticError("More working time reduced service")
    cutoff = None
    if hi["common_ratio"] >= 1:
        cutoff = program(items, targets, **args)
    z = {
        "rows": len(items),
        "face_t": round(fsum(x.tonnes for x in items), 3),
        "no_route": sum(not x.sites for x in items),
        "stranded_t": round(fsum(x.tonnes for x in items if not x.sites), 3),
        "service_ratio": [lo["common_ratio"], hi["common_ratio"]],
        "min_ramp": cutoff and cutoff["transition"],
        "max_error": max(lo["residual"], hi["residual"], cutoff["residual"] if cutoff else 0),
    }
    if extended:
        z["detail"] = {}
        for a, ref in ((0, lo), (1, hi)):
            best = program(items, targets, alpha=a, kind="mix", **args)
            shift = (
                program(items, targets, alpha=a, kind="move", **args)
                if best["max_t"] >= CSI_TOTAL
                else None
            )
            z["detail"][str(a)] = {
                "pro_rata": ref,
                "max_any_t": best["max_t"],
                "min_move_t": shift and shift["change_t"],
            }
            z["max_error"] = max(
                z["max_error"], best["residual"], shift["residual"] if shift else 0
            )
    return z


def annual_cut(items):
    """Explicit Granite-only cut. In an early-start stress the most that can
    remain in the union of every lot is at most the two annual residuals."""
    only = [x for x in items if x.sites == ("granite",)]
    need = CSI_TOTAL * fsum(x.tonnes for x in only) / fsum(x.tonnes for x in items)
    capacity = 1500 * 123 / 365 + 2800 * 61 / 365 + 2800
    base = (capacity - sum(OUTPUT[y]["granite"] for y in (2018, 2019))) * UNIT
    change = (1500 * 18 + 1300 * 31) / 365 * UNIT
    return {
        "orders": len(only),
        "t": round(need, 3),
        "late_t": round(base, 3),
        "increase_t": round(change, 3),
        "min_ramp": round((need - base) / change, 9),
        "gap_t": round(need - base, 3),
        "least_usable_early": round(need / (base + change), 9),
    }


def reference(items, targets, alpha, usable):
    jobs = [x.lots()[0] for x in items]
    slots, delta = ramp([])
    active = capacity(slots, delta, alpha)
    rates, _ = smooth(targets, slots=active)
    budget = [replace(r, per_day=r.per_day * usable) for r in rates]
    return {
        **summary(items, resize(items, "clarified"), budget),
        **switch(compress(jobs, budget), CSI_TOTAL),
    }


def investigation(book, inputs, source):
    original = orders(book, inputs, "csi")
    if len(original) != 238 or len({x.req.doc for x in original}) != 238:
        raise ValueError("Wrong matched scope")
    targets = volumes(source)

    def route(**kwargs):
        return [compatible(x, **kwargs) for x in original]

    strict = route()
    width_free = route(width=False)
    records = [x for x in strict if x.sites]
    origins = [x for x in width_free if "BRAZIL" not in x.req.origins]
    in_period = [
        x for x in origins if date(2018, 4, 29) <= us_date(x.req.received) <= date(2018, 7, 2)
    ]
    denials = [x for x in width_free if "denied_production" in book.flags[x.req.doc]]
    history = [replace(x, tonnes=x.form.past / 1000) for x in width_free if x.form.past]
    scale = CSI_TOTAL / fsum(x.tonnes for x in history)
    if any(scale * x.tonnes > x.req.tonnes for x in history):
        raise ValueError("Projected history exceeds face")
    history = [replace(x, tonnes=x.tonnes * scale) for x in history]

    def solve(items, **args):
        return run_case(items, targets, **args)

    cases = {
        "all": solve(width_free, extended=True),
        "width": solve(strict, extended=True),
        "feasible_only": solve(records),
        "explicit": solve(route(explicit=True), extended=True),
        "epd": solve(route(source="epd"), extended=True),
        "epd_relaxed": solve(route(source="epd", extra=0.25, width=False)),
        "gary_9_relaxed": solve(route(source="epd", extra=1.60, width=False)),
        "filing_relaxed": solve(route(source="filing", extra=0.25, width=False)),
        "early_june": solve(width_free, early=date(2018, 6, 1)),
        "no_brazil": solve(origins),
        "possible_court_subset": solve(in_period),
        "denied_production": solve(denials),
        "nonzero_history": solve([x for x in width_free if x.form.past]),
        "history_weights": solve(history),
        "without_215": solve([x for x in width_free if x.form.dims[0][0] != 215]),
        "extra_width_restricted": solve(route(source="epd", extra=1.60)),
        **{f"usable_{s:g}": solve(width_free, usable=s) for s in (0.8, 0.85, 0.9, 0.95)},
        **{f"lag_{d}": solve(width_free, lag=d) for d in (0, 60, 90, 145)},
    }
    # The last start is within 2019 support for these 238 requests.
    cut = annual_cut(width_free)
    if (
        abs(cut["min_ramp"] - cases["all"]["min_ramp"]) > 1e-7
        or abs(cut["gap_t"] - cases["all"]["detail"]["0"]["min_move_t"]) > 0.005
    ):
        raise ArithmeticError("Simple cut not sharp")
    earlier = direct(resize(width_free, "clarified"), targets)
    if abs(earlier["ratio"] - cases["all"]["service_ratio"][0]) > 1e-7:
        raise ArithmeticError("Assignment LP disagrees")
    if not all(
        x.sites == y.sites for x, y in zip(strict, route(source="epd", extra=0.25), strict=True)
    ):
        raise ValueError("Directory/EPD comparison changed")
    return {
        "cut": cut,
        "scenarios": cases,
        "old_dispatch": earlier,
        "routes": [
            [
                s,
                sum(x.sites == tuple(s) for x in strict),
                round(fsum(x.tonnes for x in strict if x.sites == tuple(s)), 3),
            ]
            for s in sorted({x.sites for x in strict})
        ],
        "smooth": {
            f"ramp_{a:g}_use_{u:g}": reference(strict, targets, a, u)
            for a, u in [(0, 1), (0.5, 1), (1, 1), (1, 0.90), (1, 0.75)]
        },
    }
