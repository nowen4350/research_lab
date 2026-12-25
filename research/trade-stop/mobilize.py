"""Compare the ripple effects of a trade shock and an extra final order."""

import numpy as np
from market_allocation import domestic, shares, shock
from origin_trace import pct

COUNTRIES = ("US", "CN")


def requirements(technology, orders):
    """Least nonnegative x for x >= A x + orders by monotone iteration.

    With a nonnegative inverse (I-A)^-1, the residual multiplied by that
    inverse gives an upper correction even if some orders are negative.
    """
    if np.min(technology) < 0:
        raise ValueError("Technology must be nonnegative")
    inv = np.linalg.inv(np.eye(len(orders)) - technology)
    if np.min(inv) < -1e-10:
        raise ValueError("Inverse is not nonnegative")
    lower = np.zeros_like(orders, dtype=float)
    for _ in range(600):
        new = np.maximum(0, technology @ lower + orders)
        residual = np.maximum(new - lower, 0)
        if residual.max() < 1e-8:
            upper = lower + inv @ residual
            if np.max(technology @ upper + orders - upper) > 1e-6 or np.max(upper - lower) > 1e-6:
                raise ArithmeticError("Poor bracket")
            return lower, upper
        lower = new
    raise ArithmeticError("Nonconvergence")


def headroom(net, country, keep, order=None):
    """Other surviving imports and exports stay fixed. No expansion on foreign routes."""
    a = net.areas.index(country)
    foreign = np.arange(net.c) != a
    trade = net.trade * keep
    inflow = trade[foreign, :, a].sum(axis=0)
    exports = trade[a][:, foreign].sum(axis=1)
    orders = net.demand[a] + exports - inflow
    if order is not None:
        pos = net.sectors.index(order)
        orders[pos] += net.demand[a, pos]
    lo, hi = requirements(shares(net)[a], orders)
    base = net.output[a]
    missing = {
        net.sectors[j]: round(float(hi[j]), 8)
        for j in range(net.s)
        if base[j] == 0 and hi[j] > 1e-6
    }
    factors = np.divide(hi, base, out=np.zeros_like(base), where=base > 0)
    lower = np.divide(lo, base, out=np.zeros_like(base), where=base > 0)
    if np.max(factors - lower) > 1e-6:
        raise ArithmeticError("Wide bracket")
    above = [k for k in np.argsort(-factors) if factors[k] > 1.0000001]
    return {
        "zero_base_required_million": missing,
        "count_above": len(above),
        "total_extra_pct": pct(np.maximum(hi - base, 0).sum() / base.sum()),
        "direct_class_ratio": None if order is None else round(float(factors[pos]), 6),
        "top_classes": {net.sectors[j]: round(float(factors[j]), 6) for j in above[:5]},
        "largest_other_ratio": round(
            float(max([1.0] + [factors[j] for j in above if net.sectors[j] != order])), 6
        ),
    }


def caps(net, country, keep, **params):
    summary = {}
    for shape in ("aggregate", "basket"):
        solution, scale = domestic(net, keep, country, shape=shape, **params)
        summary[shape] = pct(solution.level / scale)
    if not 0 <= summary["basket"] <= summary["aggregate"] <= 100:
        raise AssertionError(summary)
    return summary


def corner(net, country, keep):
    """Report an upper bound on the common floor when protecting outside orders."""
    x, y = domestic(net, keep, country, shape="basket")
    i = net.areas.index(country)
    prices = x.prices
    rent = prices - prices @ shares(net)[i]
    values = np.maximum(rent, 0) * net.output[i]
    top = int(np.argmax(values))
    # Check whether removing just that class's capacity limit helps.
    scales = np.ones(net.s)
    scales[top] = 2
    c, _ = domestic(net, keep, country, shape="basket", scale=scales)
    return {
        "sector": net.sectors[top],
        "baseline_pct": pct(x.level / y),
        "double_one_ceiling_pct": pct(c.level / y),
    }


def local_choices(net):
    bilateral = shock(net)
    options = {
        "normal": (shock(net, False), {}),
        "direct": (bilateral, {}),
        "goods_only": (shock(net, goods_only=True), {}),
        "outside_loss_05": (shock(net, interdiction=0.05), {}),
        "outside_loss_25": (shock(net, interdiction=0.25), {}),
        "outside_loss_50": (shock(net, interdiction=0.50), {}),
        "capacity_10": (bilateral, {"capacity": 1.1}),
        "foreign_10": (bilateral, {"extra": 0.10}),
        "combined_10": (bilateral, {"extra": 0.10, "capacity": 1.1}),
        "release_10": (bilateral, {"release": 0.1}),
    }
    result = {}
    for country in COUNTRIES:
        scenarios = {
            key: caps(net, country, k, **v)
            for key, (k, v) in options.items()
            if not key.startswith("outside_") or country == "US"
        }
        if min(scenarios["normal"].values()) != 100:
            raise ValueError("Baseline infeasible")
        mobilize = {}
        for k, keep in [("normal", options["normal"][0]), ("direct", bilateral)]:
            mobilize[k] = {
                item or "unchanged": headroom(net, country, keep, item)
                for item in [None, "C24", "C27", "C28", "C30"]
            }
        result[country] = {
            "scenarios": scenarios,
            "minimum_capacities": mobilize,
            "common_floor": corner(net, country, bilateral),
        }
    return result
