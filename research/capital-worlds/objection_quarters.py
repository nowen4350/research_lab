"""Sharp timing bounds conditional on reported output and assumed operating ceilings.

For each set of jobs, a Hall inequality involves the union of eligible site-time
slots. Minimize residual capacity over *all* allocations of previous production
matching the reports. This yields a guaranteed bound. To find the favorable
bound optimize over previous production subject to every Hall inequality at once.
"""

import json
from dataclasses import dataclass
from datetime import date

from objection_flow import Rate, compress, frontier
from objection_supply import AK, AK_CAP, AK_USAGE, CSI, CSI_TOTAL, MOTION, NET, OUTPUT, US, US_CAP


def volumes(path):
    src = json.loads(path.read_text())
    if src["q2"]["restart_months_2018"] != [6, 10]:
        raise ValueError("Changed restart dates")
    targets = {}
    for k, y in enumerate((2019, 2018)):
        values = [src[f"q{j}"]["three_months"][k] for j in (1, 2, 3)]
        ytd = [src["q2"]["six_months"][k], src["q3"]["nine_months"][k]]
        if any(abs(sum(values[:n]) - v) > 1 for n, v in enumerate(ytd, 2)):
            raise ValueError("Inconsistent quarterly transcription")
        targets[y] = values, ytd
    for check in src["checks"]:
        n = check["quarters"]
        if (
            targets[2018][0][n - 1] != check["period"]
            or targets[2018][1][n - 2] != check["cumulative"]
        ):
            raise ValueError("Different contemporary release")
    return targets


def segments(lots, use_motion=True):
    """Partition at every release, deadline, quarter and operating change."""
    slots = []
    for y in sorted(OUTPUT):
        end = date(y + 1, 1, 1)
        edges = {v for lot in lots for v in (lot.start, lot.end) if v.year == y}
        plants = US + AK if any(p in AK for j in lots for p in j.plants) else US
        for plant in plants:
            cap = US_CAP[plant] if plant in US else AK_CAP[plant] * (1 - AK_USAGE) / (1000 * NET)
            op = ((1, cap),)
            if use_motion:
                op = MOTION.get((plant, y), op)
            boundaries = sorted(
                {date(y, m, 1) for m in (1, 4, 7, 10)}
                | {date(y, m, 1) for m, _ in op}
                | edges
                | {end}
            )
            for a, b in zip(boundaries[:-1], boundaries[1:], strict=True):
                per_year = [v for m, v in op if m <= a.month][-1]
                if per_year:
                    slots.append((plant, a, b, per_year * (b - a).days / 365))
    return slots


def inequalities(lots, slots):
    """Retain the most demanding subset for each distinct neighborhood."""
    import numpy as np

    demand = {}
    for job in lots:
        mask = tuple(
            i
            for i, (s, a, b, _) in enumerate(slots)
            if s in job.plants and job.start <= a and b <= job.end
        )
        demand[mask] = demand.get(mask, 0.0) + job.demand / (1000 * NET)
    unions = {frozenset(): 0.0}
    for mask, d in demand.items():
        for subset, w in list(unions.items()):
            new = subset.union(mask)
            unions[new] = max(unions.get(new, 0.0), w + d)
        if len(unions) > 50_000:
            raise ValueError("Use a cut-generation solver on larger problems")
    rows, totals = [], []
    for scope, total in unions.items():
        if total > 0:
            rows.append([float(i in scope) for i in range(len(slots))])
            totals.append(total)
    return len(demand), np.asarray(rows), np.array(totals)


@dataclass
class Ledger:
    eq: object
    target: object
    limits: object
    rhs: object
    bounds: list
    err: float = 0.0

    def solve(self, c, *, extra=None):
        import numpy as np
        from scipy.optimize import linprog

        a, b, u, v = self.eq, self.target, self.limits, self.rhs
        bounds = self.bounds
        if extra is not None:
            rows, targets = extra
            a = np.column_stack([a, np.zeros(len(a))])
            u = np.vstack([np.column_stack([u, np.zeros(len(u))]), rows])
            v = np.r_[v, targets]
            bounds = bounds + [(0, None)]
        res = linprog(
            c,
            A_eq=a,
            b_eq=b,
            A_ub=u,
            b_ub=v,
            bounds=bounds,
            method="highs-ds",
            options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
        )
        if not res.success:
            raise ValueError(res.message)
        x = res.x
        lb = np.array([lo for lo, hi in bounds])
        ub = np.array([hi if hi is not None else 0 for lo, hi in bounds])
        pos = len(self.bounds)
        ye, yu, yl, yh = (z.marginals for z in (res.eqlin, res.ineqlin, res.lower, res.upper))
        dual = b @ ye + v @ yu + lb @ yl + ub @ yh
        err = max(
            0.0,
            abs(c @ x - dual),
            float(np.max(abs(a @ x - b))),
            float(np.max(u @ x - v, initial=0)),
            float(np.max(lb - x)),
            float(np.max(x[:pos] - ub[:pos])),
            float(np.max(yu, initial=0)),
            float(np.max(-yl)),
            float(np.max(yh)),
            float(np.max(abs(c - a.T @ ye - u.T @ yu - yl - yh))),
        )
        if extra is not None:
            err = max(err, abs(yh[-1]))
        if not err < 1e-6:
            raise ArithmeticError(("Quarterly primal/dual error", err))
        self.err = max(self.err, err)
        return x


def production(slots, targets=None, tolerance=1.0):
    import numpy as np

    eq, b, mat, d = [], [], [], []
    for y in sorted(OUTPUT):
        for p in US:
            eq.append([float(s == p and a.year == y) for s, a, _, _ in slots])
            b.append(OUTPUT[y][p])
        if targets is None:
            continue
        values, cumulative = targets[y]
        quarters = np.asarray(
            [
                [
                    float(s in US and a.year == y and ((a.month - 1) // 3) == j)
                    for s, a, _, _ in slots
                ]
                for j in range(3)
            ]
        )
        rows = [*quarters, quarters[:2].sum(axis=0), quarters.sum(axis=0)]
        for row, q in zip(rows, values + cumulative, strict=True):
            mat.extend([row, -row])
            d.extend([q + tolerance, -q + tolerance])
    return Ledger(
        np.asarray(eq),
        np.array(b),
        np.array(mat).reshape(-1, len(slots)),
        np.array(d),
        [(0, v if s in US else 0.0) for s, _, _, v in slots],
    )


def extremum(lots, slots, model, cap, neighborhoods, demands, priority=None):
    """Sharp min_b min_H and max_b min_H ratios. Report checked primal witnesses."""
    import numpy as np

    gross = neighborhoods @ cap
    minimum = []
    schedules = []
    cache = {}
    variable = np.array([p in US for p, *_ in slots])
    for row in neighborhoods:
        key = row[variable].tobytes()
        if key not in cache:
            cache[key] = model.solve(-row)
        x = cache[key]
        minimum.append(max(0.0, float(row @ (cap - x))))
        schedules.append(x)
    minimum = np.asarray(minimum)
    k = int(np.argmin(minimum / demands))
    ceiling = model.solve(
        np.r_[np.zeros(len(slots)), -1.0], extra=(np.column_stack((neighborhoods, demands)), gross)
    )
    lo, hi = minimum[k] / demands[k], ceiling[-1]

    def verify(x, target):
        remaining = [
            Rate(s, a, b, max(0, v - used) * 1000 * NET / (b - a).days)
            for (s, a, b, v), used in zip(slots, x, strict=True)
        ]
        actual = frontier(compress(lots, remaining))["ratio"]
        if abs(target - actual) > 1e-8:
            raise ArithmeticError(("Hall bound does not match max flow", actual, target))
        return max(0.0, float(actual))

    worst = verify(schedules[k], lo)
    best = verify(ceiling[:-1], hi)
    # To guarantee every possible sub-bundle up to T, replace D(B) by
    # min(D(B),T). For the sharp largest T only deficient sets can bind.
    deficient = minimum < demands - 1e-7
    max_guaranteed = min(np.max(demands), np.min(minimum[deficient], initial=np.inf))
    any_mix = minimum / np.minimum(CSI_TOTAL / (1000 * NET), demands)
    report = {
        "service_ratio_range": [round(worst, 9), round(best, 9)],
        "pro_rata_t_range": [round(v * max(demands) * 1000 * NET, 3) for v in (worst, best)],
        "worst_cut_demand_t": round(demands[k] * 1000 * NET, 3),
        "worst_cut_capacity_t": round(minimum[k] * 1000 * NET, 3),
        "all_bundles_through_t": round(max_guaranteed * 1000 * NET, 3),
        "ratio_any_bundle_2_3mt": round(min(any_mix), 9),
        "worst_pro_rata_at_2_3mt": round(worst * max(demands) * 1000 * NET / CSI_TOTAL, 9),
    }
    if priority is not None:
        report["priority"] = competition(
            lots, slots, priority, neighborhoods, demands, minimum, gross, model
        )
    report["max_primal_dual_residual"] = round(float(model.err), 12)
    return report


def timing_limits(
    orders,
    targets,
    *,
    delay=30,
    motion=True,
    clock="annual",
    tolerance=1.0,
    priority=False,
    shorten=0,
):
    from dataclasses import replace
    from datetime import timedelta

    import numpy as np

    lots = [q for x in orders for q in x.lots(clock, delay)]
    if shorten:
        lots = [replace(q, end=q.end - timedelta(days=shorten)) for q in lots]
    flags = [x.req.buyer == CSI for x in orders] if priority else None
    slots = segments(lots, motion)
    model = production(slots, targets, tolerance)
    n, rows, demand = inequalities(lots, slots)
    totals = np.asarray([v for *_, v in slots])
    return {
        "groups": n,
        "distinct_cuts": len(rows),
        "slots": len(slots),
        **extremum(lots, slots, model, totals, rows, demand, flags),
    }


def challenge(orders, source):
    targets = volumes(source)
    return {
        "annual_only": timing_limits(orders, None),
        "quarterly": timing_limits(orders, targets),
        "nominal": timing_limits(orders, targets, motion=False),
        "wide_rounding": timing_limits(orders, targets, tolerance=5),
        "all_in_56_days": timing_limits(orders, targets, clock="56"),
        "all_in_import_lead": timing_limits(orders, targets, clock="import"),
        "at_post": timing_limits(orders, targets, delay=0),
        "late": timing_limits(orders, targets, delay=90),
        "independent_0_90_inner": timing_limits(orders, targets, delay=90, shorten=90),
        "independent_0_90_outer": timing_limits(orders, targets, delay=0, shorten=-90),
        "minus_14_days": timing_limits(orders, targets, shorten=14),
        "minus_30_days": timing_limits(orders, targets, shorten=30),
    }


def competition(lots, slots, priority, sets, demand, minimum, gross, model):
    """Support two demands on one plant network without selling the same slab twice.

    Priority input is the 2018 buyer's clarified envelope. Ask how much of
    all other requests can be covered in addition. The all-mixes LP lets
    dispatch depend on the mix but requires the same background schedule.
    """
    import numpy as np

    if len(lots) != len(priority):
        raise ValueError("Need one tag per order")
    mass = np.zeros((2, len(sets)))
    for lot, first in zip(lots, priority, strict=True):
        sl = [
            i
            for i, (p, a, b, _) in enumerate(slots)
            if p in lot.plants and a >= lot.start and b <= lot.end
        ]
        subset = np.all(sets[:, sl] > 0, axis=1)
        mass[int(first), subset] += lot.demand / (1000 * NET)
    if np.max(np.abs(mass.sum(axis=0) - demand)) > 1e-6:
        raise ArithmeticError("Unclosed demand cut")
    other, csi = mass
    target = CSI_TOTAL / (1000 * NET)
    if max(csi) < target or max(other) <= 0:
        raise ValueError("Insufficient demands for competition test")
    results = {
        "csi_menu_t": round(max(csi) * 1000 * NET, 3),
        "other_menu_t": round(max(other) * 1000 * NET, 3),
    }
    for key, first in (("pro_rata", csi * target / max(csi)), ("any_mix", np.minimum(csi, target))):
        crit = first > 0
        floor = min(minimum[crit] / first[crit])
        ub = model.solve(
            np.r_[np.zeros(len(slots)), -1], extra=(np.column_stack((sets, first)), gross)
        )[-1]
        limits = {"csi_alone_ratio": [round(floor, 8), round(ub, 8)]}
        for frac in (1.0, 0.75, 0.5):
            # Calls on other buyers are proportional to each original amount.
            lower = upper = None
            if frac * floor >= 1 - 1e-9:
                lower = max(
                    0.0, float(np.min(((frac * minimum - first)[other > 0]) / other[other > 0]))
                )
            if frac * ub >= 1 - 1e-9:
                upper = model.solve(
                    np.r_[np.zeros(len(slots)), -1],
                    extra=(np.column_stack((sets * frac, other)), gross * frac - first),
                )[-1]
            limits[f"other_ratio_{frac:g}"] = [
                None if v is None else round(v, 9) for v in (lower, upper)
            ]
        results[key] = limits
    return results


def competitive_markets(book, inputs, source):
    from objection_supply import orders, resize

    targets = volumes(source)
    broad = orders(book, inputs, "bulk")
    cases = {
        "positive_on_record": timing_limits(broad, targets, priority=True),
        "native": timing_limits(orders(book, inputs, "native"), targets, priority=True),
        "full_pool": timing_limits(orders(book, inputs, "permissive"), targets, priority=True),
        "production_denial": timing_limits(orders(book, inputs, "production"), targets),
        "us_only": timing_limits(orders(book, inputs, "bulk_us"), targets, priority=True),
        "non_csi": timing_limits([x for x in broad if x.req.buyer != CSI], targets),
        "buyer_code": timing_limits(resize(broad, "buyer_code"), targets),
        "csi_single_clarified": timing_limits(
            resize(orders(book, inputs, "csi_single"), "clarified"), targets
        ),
        "csi_core": timing_limits(orders(book, inputs, "csi_core"), targets),
    }
    return cases
