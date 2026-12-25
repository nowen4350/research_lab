"""Check domestic allocations again using exact arithmetic on the published grid.

A unit is one thousand same-year euros. Use ratios of activity to baseline
for production variables so the coefficients are integers. A floating solver
only proposes the witnesses. All constraints and both bounds are recomputed.
"""

from fractions import Fraction
from math import ceil, floor

import numpy as np
from compatibility import acceptance
from market_allocation import domestic, envelope, shares, shock

BILLION = 10**9
GRID = 10**12


def exact_grid(v):
    rounded = np.rint(v * 1000)
    if np.max(np.abs(rounded - 1000 * v)) > 1e-4:
        raise ValueError("Source not on the 0.001 grid")
    return rounded.astype(np.int64)


def model(net, k, keep, qualified):
    n = net.s
    base = exact_grid(net.output[k]).tolist()
    need = exact_grid(net.demand[k]).tolist()
    use = exact_grid(net.use[k]).tolist()
    trade = exact_grid(net.trade)
    # All routes in these examples are open, closed, or reduced by a quarter.
    quarters = np.rint(4 * keep).astype(np.int64)
    if not np.array_equal(keep, quarters / 4):
        raise ValueError("Unsupported delivery fraction")
    t = trade * quarters
    rhs = [Fraction(int(x), 4) for x in (t[:, :, k].sum(axis=0) - t[k, :, :].sum(axis=1))]
    limits = [Fraction(1)] * n
    if qualified:
        after = exact_grid(net.z[:, :, k, :]) * quarters[:, :, k, None]
        arrived = after.sum(axis=0).tolist()
        for i in range(n):
            for j, u in enumerate(use[i]):
                if u > 0 and 1000 * u >= base[j]:
                    limits[j] = min(limits[j], Fraction(11 * arrived[i][j], 40 * u))
    return base, need, use, rhs, limits


def bounds(data, x, y, basket):
    """Nonnegative weights suffice. Include the cap correction for every column."""
    base, need, use, rhs, limits = data
    subset = range(len(base))
    if not (len(x) == len(y) == len(limits)) or not all(
        0 <= x[i] <= limits[i] and y[i] >= 0 for i in subset
    ):
        raise ValueError("Invalid primal or price bounds")
    available = [rhs[i] + base[i] * x[i] - sum(use[i][j] * x[j] for j in subset) for i in subset]
    if min(available) < 0:
        raise ValueError(f"Negative available amount {float(min(available))}")
    total = sum(need)
    dual = sum(y[i] * rhs[i] for i in subset)
    for j in subset:
        saving = y[j] * base[j] - sum(y[i] * use[i][j] for i in subset)
        dual += limits[j] * max(0, saving)
    if basket:
        level = min([Fraction(1)] + [available[i] / need[i] for i in subset if need[i] > 0])
        primal = level * total
        dual += max(0, total - sum(y[i] * need[i] for i in subset))
    else:
        primal = sum(min(need[i], available[i]) for i in subset)
        dual += sum(need[i] * max(0, 1 - y[i]) for i in subset)
    if not 0 <= primal <= dual or total <= 0:
        raise ArithmeticError("Invalid certificate")
    return Fraction(primal, total), Fraction(dual, total)


def certify(net, country, keep, qualified, shape):
    k = net.areas.index(country)
    data = model(net, k, keep, qualified)
    base, need, _, rhs, limits = data
    scale = acceptance(net, keep, country) if qualified else None
    if scale is not None:
        np.testing.assert_allclose(scale, list(map(float, limits)), rtol=1e-12)
    opt, den = domestic(net, keep, country, scale=scale, shape=shape)
    # Obtain a second point slightly inside each live class to absorb grid rounding.
    active = np.array(base) > 0
    rhs_small = np.array(list(map(float, rhs))) / 1000 - active * 0.00001
    mat = shares(net)[k] - np.eye(net.s)
    cap = net.output[k] * np.array(list(map(float, limits)))
    d = np.array(need, dtype=float) / 1000
    basket = shape == "basket"
    if basket:
        a = np.column_stack((mat, d))
        safe = envelope(a, rhs_small, np.r_[np.zeros(net.s), d.sum()], np.r_[cap, 1])
    else:
        a = np.column_stack((mat, np.eye(net.s)))
        safe = envelope(a, rhs_small, np.r_[np.zeros(net.s), np.ones(net.s)], np.r_[cap, d])
    x = [
        min(limits[i], Fraction(round(GRID * safe.x[i] * 1000 / v), GRID)) if v else Fraction(0)
        for i, v in enumerate(base)
    ]
    y = [Fraction(round(GRID * item), GRID) for item in opt.prices]
    low, high = bounds(data, x, y, basket)
    lo, hi = floor(low * BILLION), ceil(high * BILLION)
    if hi - lo > 10 or not lo - 1 <= opt.level / den * BILLION <= hi + 1:
        raise ArithmeticError(f"Wide or contradictory bracket {lo} {hi} {opt.level / den}")
    return [lo, hi]


def certificates(net):
    out = {}
    for c, extra in [("US", 0), ("CN", 0), ("US", 25)]:
        keep = shock(net, interdiction=extra / 100)
        entry = {shape: certify(net, c, keep, False, shape) for shape in ("aggregate", "basket")}
        entry["qualified"] = certify(net, c, keep, True, "aggregate")
        out[f"{c}_{extra}"] = entry
    return out


def iterate(base, use, demand, grid=GRID, steps=600):
    """Bracket least production from below and above on an integer grid.

    Use an activity ratio in each positive sector. For a zero sector use
    one source unit as denominator and keep the unmet level absolute.
    Each step rounds directed quantities in that sector's own units.
    """
    n = len(demand)
    indexes = range(n)
    if not n or grid <= 0 or min(base) < 0 or any(len(row) != n or min(row) < 0 for row in use):
        raise ValueError("Check recipe and grid")
    if (
        len(base) != n
        or len(use) != n
        or any(not base[j] and any(use[i][j] for i in indexes) for j in indexes)
    ):
        raise ValueError("Missing output for a column with inputs")
    scale = [x or 1 for x in base]

    def need(i, state):
        return max(0, grid * demand[i] + sum(v * x for v, x in zip(use[i], state, strict=True)))

    lo = hi = [0] * n
    for depth in range(1, steps + 1):
        left = [need(i, lo) // scale[i] for i in indexes]
        right = [-(-need(i, hi) // scale[i]) for i in indexes]
        if any(left[i] < lo[i] or right[i] < hi[i] or left[i] > right[i] for i in indexes):
            raise ArithmeticError("Grid order failed")
        if right == hi:
            if any(need(i, hi) > scale[i] * hi[i] for i in indexes):
                raise ArithmeticError("Rounded upper plan is insufficient")
            return left, hi, depth
        lo, hi = left, right
    raise ArithmeticError("No finite grid witness in the allotted steps")


def order_bounds(net, local):
    """Independently check all twenty 2024 requirements against integer recipes."""
    rows = {}
    for cty in ("US", "CN"):
        for policy in ("normal", "direct"):
            keep = shock(net, ban=policy == "direct")
            base, need, use, rhs, _ = model(net, net.areas.index(cty), keep, False)
            if any(v.denominator != 1 for v in rhs):
                raise ValueError("Need integral net orders")
            for order in ("unchanged", "C24", "C27", "C28", "C30"):
                d = [
                    v * (1 + (name == order)) - int(r)
                    for name, v, r in zip(net.sectors, need, rhs, strict=True)
                ]
                lo, hi, n = iterate(base, use, d)
                positive = [j for j, v in enumerate(base) if v]
                widths = [hi[j] - lo[j] for j in positive]
                record = local[cty]["minimum_capacities"][policy][order]
                for name, v in record["top_classes"].items():
                    j = net.sectors.index(name)
                    if not lo[j] - GRID // 2000000 <= round(v * GRID) <= hi[j] + GRID // 2000000:
                        raise ArithmeticError("Reported class outside rounded range")
                flagged = record["zero_base_required_million"]
                extra = {
                    name: [lo[i], hi[i]]
                    for i, name in enumerate(net.sectors)
                    if not base[i] and hi[i] > 0
                }
                if extra.keys() != flagged.keys() or any(
                    not (
                        0 < a <= b
                        and a - GRID // 200000
                        <= round(flagged[k] * 1000 * GRID)
                        <= b + GRID // 200000
                    )
                    for k, (a, b) in extra.items()
                ):
                    raise ArithmeticError("Zero-base requirement")
                focus = set(record["top_classes"]) | ({order} if order != "unchanged" else set())
                rows[f"{cty}_{policy}_{order}"] = {
                    "rounds": n,
                    "max_width": max(widths),
                    "ratios": {
                        name: [lo[i], hi[i]] for i, name in enumerate(net.sectors) if name in focus
                    },
                    "new_thousand_units": extra,
                }
    return {"scale": GRID, "cases": rows}
