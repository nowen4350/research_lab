"""Same background production, all offers feasible individually, opposite aggregate answers.

The hidden variable is availability of a route for one thickness at plants already
listed by the seller. Hold the grade, time and total call fixed. Find a strict
margin in both directions, then independently check every individual order,
the simultaneous feasible flow, and the separating cut.
"""

from dataclasses import replace
from math import fsum

from objection_flow import Rate, compress, frontier
from objection_geometry import THICKNESS, Profile, screen
from objection_inputs import digest
from objection_quarters import inequalities, production, segments, volumes
from objection_supply import NET, US, available, orders, resize


def route(items, gaps, site, delta):
    """Only 8.75-inch work changes. 9.11 is at site in both, 8 at all named works."""
    tight = []
    for item in items:
        allowed = {size for size, distance in gaps[item.req.doc].items() if distance <= delta}
        if (
            not allowed
            or not allowed.issubset({8, 8.75, 9.11})
            or not allowed.intersection({8, 8.75})
        ):
            raise ValueError("Unexpected thickness menu")
        if 8 in allowed:
            tight.append(item)
        else:
            if site not in item.sites:
                raise ValueError("Would strand an individual offer")
            tight.append(replace(item, sites=(site,)))
    return tight


def job_mask(job, slots):
    return [float(s in job.plants and job.start <= a and b <= job.end) for s, a, b, _ in slots]


def cover_rates(slots, b, share):
    """Metric tonnes/day *after* background production and loss of usability."""
    return [
        Rate(s, a, z, max(0.0, v - x) * 1000 * NET * share / (z - a).days)
        for (s, a, z, v), x in zip(slots, b, strict=True)
    ]


def summary(items, scaled, rates):
    """Max flow rechecks with the original, unaggregated order windows."""
    records = [o.lots()[0] for o in items]
    stand_alone = [available(j.plants, j.start, j.end, rates) / j.demand for j in records]
    p = compress([x.lots()[0] for x in scaled], rates)
    res = frontier(p)
    return {
        "full_single_ok": sum(bool(v >= 1 - 1e-9) for v in stand_alone),
        "min_individual_ratio": round(float(min(stand_alone)), 9),
        "common_ratio": round(float(res["ratio"]), 9),
        "cut_capacity_t": round(float(res["cut_t"]), 3),
        "cut_demand_t": round(float(res["cut_demand_t"]), 3),
        "bottleneck_slots": len({s for j in res["binding"] for s in p.adjacency[j]}),
    }


def opposing(items, tight, targets, share=1.0):
    """Solve for a hidden schedule common to the two worlds, maximizing a uniform margin.

    Impose all Hall constraints on the flexible network for the simultaneous
    pro rata call. The narrow network must fit every full face amount separately.
    A single deficient group suffices to prove simultaneous infeasibility.
    """
    import numpy as np

    if not 0 < share <= 1 or len(items) != len(tight):
        raise ValueError("Invalid supply comparison")
    if not all(
        set(b.sites) <= set(a.sites) and a.req == b.req and a.tonnes == b.tonnes
        for a, b in zip(items, tight, strict=True)
    ):
        raise ValueError("The only permitted change is to remove routes")
    large, small = (resize(rows, "clarified") for rows in (items, tight))
    jobs = [x.lots()[0] for x in large]
    slots = segments(jobs)
    cap = np.array([v for s, a, b, v in slots])
    model = production(slots, targets)
    _, rows, demand = inequalities(jobs, slots)
    single = [x.lots()[0] for x in tight]
    face = np.array([j.demand / (1000 * NET) for j in single])
    masks = np.array([job_mask(j, slots) for j in single])
    changed = np.array([x.sites != y.sites for x, y in zip(items, tight, strict=True)])
    if not changed.any():
        raise ValueError("Need a nontrivial alternative")
    union = masks[changed].max(axis=0)
    restricted = sum(x.tonnes for x, keep in zip(small, changed, strict=True) if keep) / (
        1000 * NET
    )
    # Rows A, q correspond to A share*(cap - b) >= q*(1+margin).
    # For the one separating set require <= q*(1-margin) instead.
    A = np.vstack((rows, masks, -union)) * share
    rhs = np.r_[demand, face, -restricted]
    limits = np.column_stack([A, abs(rhs)])
    objective = np.r_[np.zeros(len(cap)), -1]
    try:
        fit = model.solve(objective, extra=(limits, A @ cap - rhs))
    except ValueError as e:
        if "infeasible" in str(e).lower():
            return None
        raise
    b, margin = fit[:-1], float(fit[-1])
    rates = cover_rates(slots, b, share)
    high = summary(items, large, rates)
    low = summary(tight, small, rates)
    if (
        min(low["min_individual_ratio"], high["min_individual_ratio"], high["common_ratio"])
        < 1 + margin - 1e-7
        or low["common_ratio"] > 1 - margin + 1e-7
        or (margin > 1e-7 and min(low["full_single_ok"], high["full_single_ok"]) < len(items))
    ):
        raise ArithmeticError("A witness failed the direct dispatch check")
    return {
        "margin": round(margin, 9),
        "max_primal_dual_residual": round(model.err, 12),
        "background": digest(
            [
                [s, str(a), str(z), round(float(v), 9)]
                for (s, a, z, _), v in zip(slots, b, strict=True)
            ]
        ),
        "broad": high,
        "narrow": low,
        "restricted_t": round(float(restricted * 1000 * NET), 3),
        "eligible_restricted_t": round(float(union @ (cap - b) * 1000 * NET * share), 3),
    }


def reversals(book, inputs, source):
    strict = orders(book, inputs, "csi")
    gaps = screen(strict, Profile(THICKNESS, 106, 480))
    targets = volumes(source)
    out = {}
    for name, delta in (("eligible_only", 0), ("quarter_mm", 0.25)):
        records = [x for x in strict if min(gaps[x.req.doc].values()) <= delta]
        possible = set.intersection(*(set(x.sites) for x in records if x.form.dims[0][0] != 200))
        attempts = {}
        for site in US:
            if site in possible:
                tight = route(records, gaps, site, delta)
                for share in (1.0, 0.9, 0.75):
                    attempts[f"{site}_{share:g}"] = opposing(records, tight, targets, share)
        if not any(z and z["margin"] > 1e-6 for z in attempts.values()):
            raise ArithmeticError("No positive-margin witness")
        out[name] = {
            "original_orders": len(records),
            "original_t": round(fsum(x.tonnes for x in records), 3),
            "attempts": attempts,
        }
    return out


def smooth(targets, tolerance=1.0, *, slots=None):
    """Request-free reference. Maximize binary entropy of each unit's usage.

    Site-year and firm-quarter output constraints give an additive site +
    quarter logit for use of available capacity. Take each single quarter
    figure literally, allow rounding of the cumulative figures. No fitting
    to orders, mill targeting, denials, calls, or witnesses.
    """
    import numpy as np
    from objection_supply import OUTPUT
    from scipy.optimize import root
    from scipy.special import expit

    if slots is None:
        slots = segments([])
    cap = np.asarray([v for s, a, z, v in slots])
    x = np.zeros_like(cap)
    stats = {}
    for year in sorted(targets):
        ix = [i for i, (s, a, z, v) in enumerate(slots) if a.year == year]
        cells = [slots[i] for i in ix]
        design = np.array(
            [[float(site == k) for site, a, b, c in cells] for k in US]
            + [[float((a.month - 1) // 3 == q) for site, a, b, c in cells] for q in range(3)]
        )
        target = np.r_[[OUTPUT[year][k] for k in US], targets[year][0]]

        def system(params, data=design, supply=cap[ix], totals=target):
            p = expit(data.T @ params)
            residual = data @ (supply * p) - totals
            jac = (data * (supply * p * (1 - p))) @ data.T
            return residual, jac

        sol = root(system, np.zeros(len(target)), jac=True, options={"xtol": 1e-11})
        if not sol.success or np.max(abs(sol.fun)) > 1e-6:
            raise ArithmeticError("Unable to reproduce company output")
        x[ix] = cap[ix] * expit(design.T @ sol.x)
        stats[str(year)] = {
            "reported_gap_kt": round(float(np.max(abs(sol.fun))), 10),
            "utilization": {
                k: [round(float(x[i] / cap[i]), 6) for i in ix if slots[i][0] == k] for k in US
            },
        }
    model = production(slots, targets, tolerance)
    if (
        np.max(abs(model.eq @ x - model.target)) > 1e-6
        or np.max(model.limits @ x - model.rhs) > 1e-6
    ):
        raise ArithmeticError("Smooth reference is inconsistent with reported output")
    return cover_rates(slots, x, 1.0), stats


def same_operations(items, tight, rates):
    high = summary(items, resize(items, "clarified"), rates)
    low = summary(tight, resize(tight, "clarified"), rates)
    need = max(1 / high["common_ratio"], 1 / low["min_individual_ratio"])
    before = 1 / low["common_ratio"]
    possible = need <= 1 and need < before
    return {
        "broad": high,
        "narrow": low,
        "min_usable_for_all_singles_and_broad": round(need, 8),
        "min_usable_for_narrow": round(before, 8),
        "reversal": possible,
        "grid_reversals": [
            s for s in (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0) if need <= s < before
        ],
    }


def benchmark(book, inputs, path):
    items = orders(book, inputs, "csi")
    gaps = screen(items, Profile(THICKNESS, 106, 480))
    rates, stats = smooth(volumes(path))
    out = {"schedule": stats}
    for tag, delta in (("eligible_only", 0), ("quarter_mm", 0.25)):
        rows = [x for x in items if min(gaps[x.req.doc].values()) <= delta]
        tests = {}
        for site in sorted(set.intersection(*(set(x.sites) for x in rows))):
            tests[site] = same_operations(rows, route(rows, gaps, site, delta), rates)
        out[tag] = tests
    return out


def switch(problem, target):
    """Minimum tonnes reassigned to other filings at fixed aggregate demand.

    The loss of service under the original pro rata caps is a necessary
    lower bound. Require a feasible assignment attaining it. The LP also
    checks the max flow on the larger market.
    """
    import numpy as np
    from objection_flow import allocate
    from scipy.optimize import linprog

    faces = np.array([q.demand for q in problem.lots])
    if not 0 < target <= sum(faces):
        raise ValueError("Aggregate call outside filing menu")
    scale = target / fsum(faces)
    given = allocate(problem, scale)
    free = allocate(problem)
    if free.served < target - 1e-5:
        return {"face_service_t": round(float(free.served), 3), "shift_t": None}
    routes = [(i, j) for i, neighbors in enumerate(problem.adjacency) for j in neighbors]
    n, m = len(faces), len(routes)
    # One column per legal dispatch, then an excess variable per group.
    rows = np.zeros((len(problem.slots) + 2 * n, m + n))
    for k, (i, j) in enumerate(routes):
        rows[i, k] = rows[i + n, k] = rows[j + 2 * n, k] = 1
    rows[n : 2 * n, m:] = -np.eye(n)
    caps = np.r_[faces, faces * scale, problem.caps]
    charge = np.r_[np.zeros(m), np.ones(n)]
    result = linprog(
        charge,
        A_ub=rows,
        b_ub=caps,
        A_eq=np.atleast_2d(1 - charge),
        b_eq=[target],
        method="highs-ds",
    )
    if not result.success:
        raise ArithmeticError("Unable to certify alternative call basket")
    z = result.x
    dest = rows[:n] @ z
    movement = np.maximum(dest - faces * scale, 0.0).sum()
    err = max(
        abs(target - np.sum(dest)),
        np.max(rows @ z - caps),
        np.max(-z),
        abs(movement - result.fun),
        abs(movement + given.served - target),
    )
    if not err < 1e-5:
        raise ArithmeticError("Bounds on supply reassignment disagree")
    return {
        "face_service_t": round(float(free.served), 3),
        "direct_pro_rata_service_t": round(float(given.served), 3),
        "shift_t": round(float(movement), 3),
        "shift_fraction": round(float(movement / target), 9),
        "certified_gap_t": round(float(given.mass * scale - given.capacity), 3),
        "residual": round(float(err), 10),
    }


def fixed_tests(book, inputs, source):
    """Re-run the common operating profile with 90 percent of unused capacity."""
    rates, _ = smooth(volumes(source))
    share = 0.9
    budget = [replace(r, per_day=r.per_day * share) for r in rates]
    base = orders(book, inputs, "csi")
    gaps = screen(base, Profile(THICKNESS, 106, 480))
    result = {"usable": share}
    for key, delta in (("eligible_only", 0), ("quarter_mm", 0.25)):
        items = [x for x in base if min(gaps[x.req.doc].values()) <= delta]
        tight = route(items, gaps, "gary", delta)
        case = {}
        for label, rows in (("broad", items), ("narrow", tight)):
            p = compress([x.lots()[0] for x in rows], budget)
            case[label] = {
                **summary(rows, resize(rows, "clarified"), budget),
                **switch(p, 2_300_000),
            }
        result[key] = case
    return result
