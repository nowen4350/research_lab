"""Upper envelopes for final service with fixed intermediate requirements.

Everything is in same-year, basic-price units. No prices are formed here.
A feasible allocation is not an equilibrium. See economy.md for interpretation.
"""

from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy.optimize import linprog

TOL = 0.0001


@dataclass(frozen=True)
class Result:
    level: float
    x: np.ndarray
    prices: np.ndarray
    violation: float
    gap: float


def envelope(a, b, objective, cap):
    """Max objective at A x <= b, 0 <= x <= cap. Check a primal and a dual bound.

    For any nonnegative y, b.y + cap.(c - A'y)+ bounds the optimum from above.
    All decision variables have finite upper bounds. Use the original units.
    """
    b = np.asarray(b, dtype=float)
    cap = np.asarray(cap, dtype=float)
    c = np.asarray(objective, dtype=float)
    if not (np.isfinite(b).all() and np.isfinite(c).all()):
        raise ValueError("Invalid rhs or objective")
    if not np.isfinite(cap).all() or np.min(cap) < 0:
        raise ValueError("Bounds must be finite and nonnegative")
    answer = linprog(
        -c,
        A_ub=a,
        b_ub=b,
        bounds=np.column_stack((np.zeros_like(cap), cap)),
        method="highs-ipm" if c.size > 5000 else "highs-ds",
        options={"dual_feasibility_tolerance": 1e-9, "primal_feasibility_tolerance": 1e-8},
    )
    if not answer.success:
        raise ValueError(answer.message)
    x = answer.x
    raw = c @ x
    y = np.maximum(-answer.ineqlin.marginals, 0)
    bound = b @ y + cap @ np.maximum(c - a.T @ y, 0)
    error = max(0, float(np.max(a @ x - b)), float(-x.min()), float(np.max(x - cap)))
    gap = abs(bound - raw) / max(1, abs(raw))
    if error > TOL or gap > 1e-6:
        raise ValueError(f"Numerics {error} {gap}")
    return Result(float(raw), x, y, error, float(gap))


def shares(net):
    """Technology by area, producing sector columns. Keep true cost coefficients."""
    denominator = net.output[:, None, :]
    return np.divide(net.use, denominator, out=np.zeros_like(net.use), where=denominator > 0)


def shock(net, ban=True, goods_only=False, interdiction=0, withhold=0):
    """Fractions delivered on existing relationships. Keep direct changes disjoint.

    Interdiction is the share of all remaining imported goods into the US that
    also becomes unavailable. Withholding is the share of goods from China to
    third parties that becomes unavailable. These are assumptions, not tactics.
    """
    if not 0 <= interdiction <= 1 or not 0 <= withhold <= 1:
        raise ValueError("Use fractional losses")
    keep = np.ones_like(net.trade)
    us, cn = net.areas.index("US"), net.areas.index("CN")
    mask = net.goods if goods_only else slice(None)
    if ban:
        keep[us, mask, cn] = 0
        keep[cn, mask, us] = 0
    for i in range(net.c):
        if i not in (us, cn):
            keep[i, net.goods, us] = 1 - interdiction
            keep[cn, net.goods, i] = 1 - withhold
    return keep


def domestic(
    net, keep, country, *, capacity=1, buffer=0, extra=0, release=0, shape="basket", scale=None
):
    """Local response under fixed external purchases and commitments.

    With headroom outside, *assume* other suppliers can deliver extra times
    baseline, no more than the lost imports. Do not assume this simultaneously
    for multiple buyers. Check joint feasibility separately in world().
    """
    if not (0 <= buffer <= 1 and extra >= 0 and capacity >= 1 and 0 <= release <= 1):
        raise ValueError("Invalid offsets")
    area = net.areas.index(country)
    n = net.s
    other = np.arange(net.c) != area
    actual = net.trade * keep
    received = actual[other, :, area].sum(axis=0)
    baseline = net.trade[other, :, area].sum(axis=0)
    lost = baseline - received
    aid = buffer * lost * net.goods
    aid += np.minimum(extra * received, np.maximum(lost - aid, 0))
    exports = actual[area][:, other].sum(axis=1) * (1 - release)
    demand = net.demand[area]
    input_needs = shares(net)[area]
    cap = net.output[area] * capacity
    if scale is not None:
        if capacity != 1 or extra or buffer:
            raise ValueError("Recompute compatible shares before adding relief")
        cap = net.output[area] * np.asarray(scale)
    rhs = received + aid - exports
    production = input_needs - np.eye(n)
    if shape == "basket":
        # All final uses in each class have the same fill fraction.
        a = np.column_stack([production, demand])
        c = np.r_[np.zeros(n), demand.sum()]
        upper = np.r_[cap, 1]
    elif shape == "aggregate":
        # A planner may ration individual final goods up to their entire demand.
        a = np.column_stack([production, np.eye(n)])
        c = np.r_[np.zeros(n), np.ones(n)]
        upper = np.r_[cap, demand]
    else:
        raise ValueError(shape)
    result = envelope(a, rhs, c, upper)
    return result, demand.sum()


def world(net, keep, *, objective="common", headroom=0, expansion=0, buffer=0, scale=None):
    """Reuse live routes without allocating any unit twice across destinations.

    Variables are production x, final service f, shipments t and optionally g.
    Product is indexed by producer industry. Both domestic and imported inputs
    within each such class are assumed usable anywhere inside the buyer area.
    """
    if not (0 <= buffer <= 1 and headroom >= 0 and expansion >= 0):
        raise ValueError("Invalid offsets")
    n = net.n
    permitted = net.trade * keep
    origin, prod, dest = np.nonzero(permitted > 0)
    seller = origin * net.s + prod
    buyer = dest * net.s + prod
    width = len(origin)
    cols = np.arange(width)
    v = np.ones(width)
    outbound = sparse.coo_matrix((v, (seller, cols)), shape=(n, width))
    inbound = sparse.coo_matrix((v, (buyer, cols)), shape=(n, width))
    active = permitted[origin, prod, dest]
    cap = net.output.ravel() * (1 + headroom)
    if scale is not None:
        if headroom or expansion or buffer:
            raise ValueError("Recompute compatible shares before adding relief")
        cap = net.output.ravel() * np.asarray(scale).ravel()
    # Domestic sales may absorb output formerly exported. Foreign routes
    # grow only against positive historical flows, including under diversion.
    route = np.where(origin == dest, cap[seller], active * (1 + expansion))
    demand = net.demand.ravel()
    tech = sparse.block_diag(shares(net), format="csr")
    unit = sparse.eye(n, format="csr")
    mat = sparse.bmat([[-unit, None, outbound], [tech, unit, -inbound]], format="csr")
    stocks = ((net.trade - permitted).sum(axis=0) * net.goods[:, None]).T.ravel() * buffer
    b = np.r_[np.zeros(n), stocks]
    upper = np.r_[cap, demand, route]
    target = np.zeros_like(upper)
    if objective == "total":
        target[n : 2 * n] = 1
    elif objective == "basket":
        # Monotonicity lets every final product use the same fraction.
        # Eliminate the individual y variables and their 3200 floor constraints.
        mat = sparse.bmat(
            [[-unit, outbound, None], [tech, -inbound, sparse.csr_matrix(demand[:, None])]],
            format="csr",
        )
        upper = np.r_[cap, route, 1]
        target = np.r_[np.zeros(n + width), demand.sum()]
    elif objective == "common":
        pool = sparse.kron(sparse.eye(net.c), np.ones((1, net.s)), format="csr")
        # Guarantee equal minimum retention per area.
        k = pool.shape[0]
        floors = sparse.hstack(
            [
                sparse.csr_matrix((k, n)),
                -pool,
                sparse.csr_matrix((k, width)),
                sparse.csr_matrix((pool @ demand)[:, None]),
            ]
        )
        top = sparse.hstack([mat, sparse.csr_matrix((2 * n, 1))])
        mat = sparse.vstack([top, floors], format="csr")
        upper = np.r_[upper, 1]
        target = np.r_[target, demand.sum()]
        b = np.r_[b, np.zeros(k)]
    else:
        raise ValueError(objective)
    result = envelope(mat, b, target, upper)
    return result, demand.sum()
