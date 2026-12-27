"""Which direct losses are consistent with the same aggregate inventory budget?"""

from fractions import Fraction as Q

import numpy as np
from scipy.optimize import linprog
from stop180_inputs import BRIDGE, GOODS, HORIZON
from stop180_network import Case
from stop180_screen import REFERENCE


def optimum(rows, budget):
    """rows are (exposed days, cost per day). Return optimal unfilled days.
    The lower bound follows by summing constraints over any set of affected
    inputs. The minimizing stocks exactly cover the excess over the bound.
    Check all prefix bounds by rational arithmetic, plus an independent LP.
    """
    if not rows or budget < 0 or any(days < 0 or w <= 0 for days, w in rows):
        raise ValueError("Invalid inputs or budget")
    lower = need = spent = Q(0)
    for gap, w in sorted(rows, reverse=True):
        need += w * gap
        spent += w
        lower = max(lower, (need - budget) / spent)
    required = sum(w * max(0, gap - lower) for gap, w in rows)
    if required > budget or (lower > 0 and required != budget):
        raise ArithmeticError("Bound has no feasible witness")
    n = len(rows)
    # Variables are worst shortfall L and targeted buffers s_i in class-equivalent days.
    # L+s_i >= gap_i, sum(cost_i*s_i) <= budget.
    a = np.zeros((n + 1, n + 1))
    a[:n, 0] = -1
    a[:n, 1:] = -np.eye(n)
    a[n, 1:] = [float(w) for _, w in rows]
    rhs = [-float(gap) for gap, _ in rows] + [float(budget)]
    fit = linprog([1] + [0] * n, A_ub=a, b_ub=rhs, method="highs")
    if not fit.success or abs(fit.fun - float(lower)) > 1e-6 or max(a @ fit.x - rhs) > 1e-6:
        raise ArithmeticError("LP and exact allocation disagree")
    return lower


def exact_days(record):
    return Q(365 * record["stock_thousands"], record["purchases_thousands"])


def stock_bounds(routes, days, *, transit=REFERENCE.transit):
    """One industry and no third-country failures or newly qualified supply.
    A fixed fraction stays proportional across all origin-input bins. The remaining
    budget is repositioned before the shock, or left in unaffected uses.
    """
    span = HORIZON - transit
    cost = sum(w * p for w, p in routes)
    if not routes or not 0 < cost < 1:
        raise ValueError("Need at least one bottleneck and some other purchases")
    out = {}
    for movable in [Q(0), Q(1, 20), Q(1, 5), Q(1)]:
        locked = (1 - movable) * days
        rows = [(max(Q(0), span - locked) * p, w) for w, p in routes]
        low = optimum(rows, movable * days)
        high = max(gap for gap, _ in rows)
        out[str(int(100 * movable))] = [round(float(v * 100 / HORIZON), 5) for v in (low, high)]
    return {
        "critical_cn_cost_pct": round(100 * float(cost), 5),
        "minimum_cover_for_zero": round(float(span * cost), 5),
        # May exceed 100% if even optimal assignment is insufficient.
        "movable_pct_for_zero": round(
            100 * float(max(Q(0), span - days) * cost / ((1 - cost) * days)), 5
        ),
        "loss_pct_by_movable_pct": out,
    }


def ledger(net, ratings, records):
    """Exact reconstruction from FIGARO's thousandths of a million EUR."""
    u, c = net.areas.index("US"), net.areas.index("CN")
    z = net.z[:, : len(GOODS), u, : len(GOODS)]
    units = np.rint(z * 1000).astype(np.int64)
    if not np.allclose(z * 1000, units, rtol=0, atol=1e-6):
        raise ArithmeticError("Check precision of use table")
    out = {}
    for buyer in BRIDGE:
        j = GOODS.index(buyer)
        amounts = units[:, :, j].sum(axis=0)
        subtotal = int(amounts.sum())
        routes = []
        for i, _ in enumerate(GOODS):
            total, cn = int(amounts[i]), int(units[c, i, j])
            if ratings[i][j] == 1 and cn:
                routes.append((Q(total, subtotal), Q(cn, total)))
        days = exact_days(records[buyer])
        result = stock_bounds(routes, days, transit=Case().transit)
        out[buyer] = result
    return out
