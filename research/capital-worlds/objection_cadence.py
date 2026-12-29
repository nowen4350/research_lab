"""Test the annual result against staggered releases and repeated shipment deadlines.

A fresh slab can wait for its due date. Track inventory separately by release
and route set. No opening stock, other sales, transfer time or new purchases.
All customers' hypothetical production competes with the same measured output.
"""

from collections import defaultdict
from datetime import date, timedelta
from math import ceil, fsum

from objection_casters import SHIP, UNIT, capacity, collapse, compatible, ramp
from objection_flow import Lot, allocate, compress
from objection_inputs import us_date
from objection_quarters import production, volumes
from objection_supply import CSI_TOTAL, OUTPUT, orders
from objection_witness import cover_rates


def deadlines(start, n, lead, transit=0):
    """A year of n equal lots, delaying fractions of a day in the seller's favor."""
    if not 1 <= n <= 365 or not 0 <= transit < lead <= 365 or (n > 1 and lead + n - 1 > 365):
        raise ValueError("Bad delivery schedule")
    return [
        start + timedelta(days=lead - transit + ceil(i * (365 - lead) / max(1, n - 1)))
        for i in range(n)
    ]


def matrices(rows, n):
    import numpy as np
    from scipy.sparse import coo_matrix

    i, j, x = [], [], []
    for k, (row, _b) in enumerate(rows):
        for p, w in row.items():
            if w:
                i.append(k)
                j.append(p)
                x.append(w)
    return coo_matrix((x, (i, j)), shape=(len(rows), n)).tocsr(), np.array([b for row, b in rows])


def verify(fit, c, eq, rhs, le, cap, bounds):
    import numpy as np

    if not fit.success:
        raise ArithmeticError(fit.message)
    x = fit.x
    y, u, low, h = (v.marginals for v in (fit.eqlin, fit.ineqlin, fit.lower, fit.upper))
    ub = np.array([b for _, b in bounds])
    if any(a != 0 for a, b in bounds):
        raise ValueError("Need zero lower bounds")
    err = max(
        abs(fit.fun - rhs @ y - cap @ u - ub @ h),
        np.max(abs(c - eq.T @ y - le.T @ u - low - h)),
        np.max(abs(eq @ x - rhs)),
        np.max(le @ x - cap),
        np.max(-x),
        np.max(x - ub),
        np.max(u),
        np.max(-low),
        np.max(h),
    )
    if err > 1e-6:
        raise ArithmeticError(("Parcel certificate residual", err))
    return float(err)


def calendar(
    items,
    targets,
    *,
    lead=80,
    parcels=45,
    lag=30,
    alpha=1.0,
    early=SHIP,
    transit=0,
    free=False,
    network=False,
    shift=False,
    granite_rounding=0.0,
    valley_rounding=0.0,
    call_t=CSI_TOTAL,
    bracket=None,
    valley_gross_t=None,
):
    """Maximize a common call ratio or the volume of a freely chosen basket.

    Work units are thousand net tons, converted to metric tonnes at 100% yield.
    For groups with identical route sets and dates the allocation can be split
    in proportion to each filing's call. Never combine different deadlines.
    """
    import numpy as np
    from scipy.optimize import linprog

    if not 0 <= alpha <= 1:
        raise ValueError("Invalid effective restart exposure")
    if shift and not free:
        raise ValueError("Mix shifts require flexible demand")
    jobs = collapse(items, lag)
    target = call_t / UNIT
    face = fsum(x.demand for x in jobs) / UNIT
    if not 0 < target <= face or (parcels == 45 and any(x.form.shipments != 45 for x in items)):
        raise ValueError("Unsupported menu")
    if bracket is None:
        due = [deadlines(job.start, parcels, lead, transit) for job in jobs]
    else:
        # Bound all unknown individual dates. Keep distinct site constraints.
        release, reference = bracket
        jobs = [Lot(release, j.end, j.plants, j.demand) for j in jobs]
        due = [deadlines(reference, parcels, lead, transit) for job in jobs]
    parts = [
        Lot(job.start, t, job.plants, job.demand / parcels)
        for job, ds in zip(jobs, due, strict=True)
        for t in ds
    ]
    base, delta = ramp(parts, early=early)
    slots = capacity(base, delta, alpha)
    if valley_gross_t is not None:
        if valley_gross_t <= 0:
            raise ValueError("Unknown Mon Valley capability")
        slots = [
            (s, a, b, valley_gross_t / UNIT * (b - a).days / 365 if s == "valley" else v)
            for s, a, b, v in slots
        ]
    ledger = production(slots, targets)
    if (
        max(abs(granite_rounding), abs(valley_rounding), abs(granite_rounding + valley_rounding))
        > 0.5
    ):
        raise ValueError("Outside nearest-thousand rounding")
    # Opposite errors at Gary keep aggregate output fixed.
    ledger.target = ledger.target.astype(float)
    before = float(ledger.target.sum())
    offsets = {
        "granite": granite_rounding,
        "valley": valley_rounding,
        "gary": -granite_rounding - valley_rounding,
    }
    for site, difference in offsets.items():
        row = [int(s == site and a.year == 2018) for s, a, b, w in slots]
        [index] = np.flatnonzero((ledger.eq == row).all(axis=1))
        ledger.target[index] += difference
    if abs(ledger.target.sum() - before) > 1e-9:
        raise ArithmeticError("Unbalanced rounding errors")
    bounds = list(ledger.bounds)

    def constraints(arr, b):
        return [
            ({k: row[k] for k in np.flatnonzero(row)}, v) for row, v in zip(arr, b, strict=True)
        ]

    eq = constraints(ledger.eq, ledger.target)
    le = constraints(ledger.limits, ledger.rhs)
    capacities = [{i: 1} for i in range(len(slots))]
    scalar = len(bounds)
    bounds.append((0.0, 0.0 if free else 100.0))
    call = []
    for job, ds in zip(jobs, due, strict=True):
        # An individual inventory equation per bucket end. The last one must clear.
        q = job.demand / UNIT
        if free:
            factor = len(bounds)
            call.append(factor)
            bounds.append((0.0, q))
            release = 1 / parcels
        else:
            factor = scalar
            release = target * q / face / parcels
        stage = defaultdict(dict)
        for k, (s, a, b, v) in enumerate(slots):
            if s in job.plants and a >= job.start and b <= ds[-1]:
                j = len(bounds)
                capacities[k][j] = 1
                stage[b][j] = 1
                bounds.append((0.0, v))
        for t in ds:
            stage[t][factor] = -release
        carry = None
        for day, row in sorted(stage.items()):
            if carry is not None:
                row[carry] = 1
            if day != ds[-1]:
                carry = len(bounds)
                row[carry] = -1
                bounds.append((0.0, face))
            eq.append((row, 0.0))
    le.extend((row, v) for row, (*_, v) in zip(capacities, slots, strict=True))
    changes = []
    if shift:
        eq.append(({j: 1 for j in call}, target))
        for j, job in zip(call, jobs, strict=True):
            changes.append(len(bounds))
            le.append(({j: 1, changes[-1]: -1}, target * job.demand / (UNIT * face)))
            bounds.append((0.0, target))
    a, b = matrices(eq, len(bounds))
    u, v = matrices(le, len(bounds))
    c = np.zeros(len(bounds))
    if shift:
        c[changes] = 1
    else:
        c[call if free else scalar] = -1
    fit = linprog(
        c,
        A_eq=a,
        b_eq=b,
        A_ub=u,
        b_ub=v,
        bounds=bounds,
        method="highs",
        options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
    )
    err = verify(fit, c, a, b, u, v, bounds)
    amount = call_t if shift else -fit.fun * (UNIT if free else call_t)
    checked = None
    if network and not free:
        rates = cover_rates(slots, fit.x[: len(slots)], 1.0)
        flow = allocate(compress(parts, rates), amount / (face * UNIT))
        checked = abs(amount - flow.served)
        if checked > 1e-5:
            raise ArithmeticError("Parcel network mismatch")
    boundary = date(2019, 1, 1)
    cuts = {}
    for site in ("valley", "granite"):
        demand = (
            fsum(x.demand for x in parts if x.plants == (site,) and x.end <= boundary)
            * target
            / face
        )
        annual = fsum(w for s, a, b, w in slots if s == site and b <= boundary)
        residual = (annual - OUTPUT[2018][site] - offsets.get(site, 0.0)) * UNIT
        cuts[site] = [round(demand, 3), round(residual, 3)]
        if not free and demand * amount / call_t > residual + 1e-5:
            raise ArithmeticError("Annual bound exceeded")
    return {
        "items": len(items),
        "parcels": len(items) * parcels,
        "group_parcels": len(parts),
        "variables": len(bounds),
        "flow_gap_t": round(float(checked), 8) if checked is not None else None,
        "residual": round(err, 11),
        "annual_bounds_t": cuts,
        "ratio": round(float(amount / call_t), 9),
        "possible_t": round(float(amount), 3),
        "reoptimized_mix": bool(free),
        "min_tonnes_reassigned": round(float(fit.fun) * UNIT, 3) if shift else None,
    }


def crossing(items, targets):
    """First day on which the relaxed 2018 Granite-only cut stops rejecting.

    Its requirement declines weakly with lag. Verify sufficiency at that
    very day independently with every other site and production constraint.
    """
    jobs = collapse(items, 0)
    total = fsum(j.demand for j in jobs)
    bound = ((1500 * 202 + 1300 * 92) / 365 - OUTPUT[2018]["granite"]) * UNIT

    def due(lag):
        return fsum(
            j.demand * CSI_TOTAL / (45 * total)
            for j in jobs
            if j.plants == ("granite",)
            for day in deadlines(j.start + timedelta(days=lag), 45, 80)
            if day <= date(2019, 1, 1)
        )

    day = next(d for d in range(0, 146) if due(d) <= bound)
    out = calendar(items, targets, lag=day, network=True)
    if out["ratio"] < 1 or day < 1 or due(day - 1) <= bound:
        raise ArithmeticError("Granite date threshold not sharp")
    return {
        "first_lag": day,
        "before_t": round(due(day - 1), 3),
        "at_t": round(due(day), 3),
        "capacity_t": round(bound, 3),
        "solution": out,
    }


def study(book, inputs, source):
    base = orders(book, inputs, "csi")
    targets = volumes(source)
    wide = [compatible(x, width=False) for x in base]
    narrow = [compatible(x) for x in base]
    subsample = [
        x
        for x in wide
        if "BRAZIL" not in x.req.origins
        and date(2018, 4, 29) <= us_date(x.req.received) <= date(2018, 7, 2)
    ]
    cases = {
        "annual": (wide, {"lead": 365, "parcels": 1}),
        "annual_late": (wide, {"lead": 365, "parcels": 1, "alpha": 0}),
        "first_80": (wide, {"network": True}),
        "first_56": (wide, {"lead": 56}),
        "first_100": (wide, {"lead": 100}),
        "first_106": (wide, {"lead": 106}),
        "first_80_ship_lag_20": (wide, {"transit": 20}),
        "first_80_early_june": (wide, {"early": date(2018, 6, 1)}),
        "first_80_no_ramp": (wide, {"alpha": 0}),
        "first_80_lag_60": (wide, {"lag": 60}),
        "first_80_lag_56_rounding": (wide, {"lag": 56, "granite_rounding": -0.49}),
        "first_80_lag_55_rounding": (wide, {"lag": 55, "granite_rounding": -0.49}),
        "first_80_lag_57_reverse": (wide, {"lag": 57, "granite_rounding": 0.49}),
        "first_80_lag_90": (wide, {"lag": 90}),
        "first_80_lag_145": (wide, {"lag": 145}),
        "first_80_free_mix": (wide, {"free": True}),
        "first_80_free_with_width": (narrow, {"free": True}),
        "first_80_move": (wide, {"free": True, "shift": True}),
        "first_80_move_with_width": (narrow, {"free": True, "shift": True}),
        "first_80_earliest_sizes": ([x for x in wide if x.form.dims[0][0] != 215], {}),
        "first_80_court_sensitivity": (subsample, {}),
        "first_80_court_free": (subsample, {"free": True}),
    }
    z = {k: calendar(rows, targets, **args) for k, (rows, args) in cases.items()}
    z["crossing"] = crossing(wide, targets)
    return z
