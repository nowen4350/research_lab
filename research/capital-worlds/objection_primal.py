"""Independent continuous LP on direct work assignments for the favorable bound.

Keep each original request distinct. Use variables for its daily-bucket flows
rather than Hall inequalities. This also checks the priority experiment when
California Steel exercises pro rata. No optimization over individual buyers.
"""

from datetime import date

from objection_supply import AK, AK_CAP, AK_USAGE, CSI, CSI_TOTAL, MOTION, NET, OUTPUT, US, US_CAP


def direct(orders, targets, priority=False, chargeable=1.0, *, schedule=False):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    if not 0 < chargeable <= 1:
        raise ValueError("Expected fraction")
    jobs = [r.lots()[0] for r in orders]
    first = [r.req.buyer == CSI for r in orders]
    total = sum(q.demand for i, q in enumerate(jobs) if first[i])
    cuts = sorted(
        {q.start for q in jobs}
        | {q.end for q in jobs}
        | {date(y, m, 1) for y in (2018, 2019) for m in (1, 4, 7, 10, 11, 12)}
        | {date(2020, 1, 1)}
    )
    cells = [(a, b, s) for a, b in zip(cuts[:-1], cuts[1:], strict=True) for s in US + AK]
    amounts = []
    background = []
    for a, b, site in cells:
        if site in US:
            capacity = US_CAP[site]
            for month, q in MOTION.get((site, a.year), ()):
                if month <= a.month:
                    capacity = q
            background.append((0, None))
            amounts.append(capacity * (b - a).days / 365)
        else:
            background.append((0, 0))
            amounts.append(AK_CAP[site] * (1 - AK_USAGE) * (b - a).days / 365 / 1000 / NET)
    # b_k, then the common multiplier, then one flow variable per feasible edge.
    t = len(cells)
    equalities = []
    limits = []
    for y in sorted(OUTPUT):
        for s in US:
            row = {i: 1 for i, (a, _, plant) in enumerate(cells) if plant == s and a.year == y}
            equalities.append((row, OUTPUT[y][s]))
        periods, ytd = targets[y]
        for a, b, v in (
            (1, 4, periods[0]),
            (4, 7, periods[1]),
            (7, 10, periods[2]),
            (1, 7, ytd[0]),
            (1, 10, ytd[1]),
        ):
            ids = [
                i
                for i, (d, _, p) in enumerate(cells)
                if d.year == y and a <= d.month < b and p in US
            ]
            for sign in [-1, 1]:
                limits.append(({i: sign for i in ids}, sign * v + 1))
    production = [{i: chargeable} for i in range(t)]
    nvar = t + 1
    for j, job in enumerate(jobs):
        row = {}
        for k, (a, b, p) in enumerate(cells):
            if p in job.plants and job.start <= a and b <= job.end:
                row[nvar] = 1
                production[k][nvar] = 1
                nvar += 1
        qty = job.demand / 1000 / NET
        if priority and first[j]:
            value = qty * CSI_TOTAL / total
        else:
            row[t] = -qty
            value = 0.0
        equalities.append((row, value))
    limits.extend((row, q * chargeable) for row, q in zip(production, amounts, strict=True))

    def matrix(rows):
        u, v, w = [], [], []
        for j, (row, _) in enumerate(rows):
            for i, k in row.items():
                u.append(j)
                v.append(i)
                w.append(k)
        sparse = coo_matrix((w, (u, v)), shape=(len(rows), nvar)).tocsr()
        return sparse, np.array([q for _, q in rows])

    eq, rhs = matrix(equalities)
    le, cap = matrix(limits)
    c = np.zeros(nvar)
    c[t] = -1
    fit = linprog(
        c,
        A_ub=le,
        b_ub=cap,
        A_eq=eq,
        b_eq=rhs,
        bounds=background + [(0, None)] * (nvar - t),
        method="highs",
        options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
    )
    if not fit.success:
        raise ValueError(fit.message)
    error = max(
        float(np.max(abs(eq @ fit.x - rhs))), float(np.max(le @ fit.x - cap)), float(-np.min(fit.x))
    )
    if not error < 1e-6:
        raise ArithmeticError("Direct LP residual")
    result = {
        "variables": nvar,
        "inequalities": len(limits),
        "equalities": len(equalities),
        "residual": round(error, 12),
        "ratio": max(0.0, round(float(fit.x[t]), 9)),
    }
    if not schedule:
        return result
    from objection_flow import Rate

    rates = [
        Rate(p, a, b, max(0.0, (amounts[i] - fit.x[i]) * chargeable) * 1000 * NET / (b - a).days)
        for i, (a, b, p) in enumerate(cells)
    ]
    return result, rates


def independent(sets, targets, results):
    out = {}
    for label, records in sets.items():
        answer = results[label]
        for priority in (False, True):
            if priority and "priority" not in answer:
                continue
            key = f"{label}_priority" if priority else label
            out[key] = direct(records, targets, priority=priority)
            want = (
                answer["priority"]["pro_rata"]["other_ratio_1"][1]
                if priority
                else answer["service_ratio_range"][1]
            )
            if abs(out[key]["ratio"] - want) > 1e-7:
                raise ArithmeticError(("Primal and cut solutions differ", key))
    return out
