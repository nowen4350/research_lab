"""A fixed-order counterexample. Each round uses the prior round's deliveries.

Orders stay fixed on every surviving relationship. Unused input deliveries
expire unless banking is enabled. Compare with the allocation envelopes.
"""

import numpy as np
from market_allocation import shock
from origin_trace import pct


def prioritize(fraction, production, final, weight):
    """Interpolate between equal fill and filling intermediate orders first.

    Do not grow any standing order. Move at most the unfilled production
    order and at most the final allocation made by proportional rationing.
    """
    shift = weight * np.minimum(production * (1 - fraction), final * fraction)
    a = fraction + np.divide(shift, production, out=np.zeros_like(shift), where=production > 0)
    b = fraction - np.divide(shift, final, out=np.zeros_like(shift), where=final > 0)
    return np.minimum(a, 1), np.maximum(b, 0)


def path(net, keep, *, floor=0.0, release=True, rounds=12, bank=False, priority=0):
    if np.any(net.demand.sum(axis=1) <= 0):
        raise ValueError("Positive demand in each region is required")
    if keep.shape != net.trade.shape or not (
        np.isfinite(keep).all()
        and keep.min() >= 0
        and keep.max() <= 1
        and 0 <= floor <= 1
        and rounds > 0
        and 0 <= priority <= 1
    ):
        raise ValueError("Bad exposure, floor or horizon")
    raw = net.trade * keep
    final = net.final.sum(axis=3) * keep
    # fraction of surviving orders relative to the original book
    booked = np.divide(raw.sum(axis=2), net.output, out=np.zeros_like(net.output), where=net.active)
    cap = np.ones_like(net.output)
    needed = net.use
    # Reorder by input class and flatten destination/user for batched matrix products.
    coefficients = (net.z * keep[:, :, :, None]).transpose(1, 0, 2, 3).reshape(net.s, net.c, net.n)
    production_orders = coefficients.sum(axis=2).T
    final_orders = final.sum(axis=2)
    cumulative = np.zeros(net.c)
    scarce = (needed > 0) & (needed >= floor * net.output[:, None, :])
    reserve = np.zeros(net.c)
    stock = np.zeros_like(needed)
    results = []
    base_demand = net.demand.sum(axis=1)
    for tick in range(1, rounds + 1):
        if release:
            fraction = np.minimum(
                1, np.divide(cap, booked, out=np.zeros_like(cap), where=booked > 0)
            )
        else:
            fraction = cap
        supplier, customer = prioritize(fraction, production_orders, final_orders, priority)
        intermediate = (
            (supplier.T[:, None, :] @ coefficients).reshape(net.s, net.c, net.s).transpose(1, 0, 2)
        )
        delivered = (customer[:, :, None] * final).sum(axis=(0, 1))
        cumulative += delivered
        actual = fraction * raw.sum(axis=2)
        if (
            np.max(abs(actual - supplier * production_orders - customer * final_orders)) > 1e-6
            or np.max(actual - cap * net.output) > 1e-6
            or abs(actual.sum() - intermediate.sum() - delivered.sum()) > 1e-5
        ):
            raise ArithmeticError("Shipments exceed output or do not clear")
        # No sharing between industries. An exempt input needs explicit stocks.
        available = intermediate + stock
        ratios = np.divide(available, needed, out=np.ones_like(needed), where=scarce)
        following = np.minimum(1, ratios.min(axis=1))
        plan = np.minimum(following, booked) if release else following
        required = needed * plan[:, None, :]
        shortage = np.maximum(required - available, 0)
        if np.max(np.where(scarce, shortage, 0)) > 1e-6 or (
            not bank and np.max(following - cap) > 1e-9
        ):
            raise ArithmeticError("Binding inputs missing or expanding path")
        if bank:
            stock = np.maximum(available - required, 0) * net.goods[None, :, None]
        if tick < rounds:
            reserve += np.where(scarce, 0, shortage).sum(axis=(1, 2))
        if tick in (1, 2, 3, 6, 12, 24, rounds):
            row = {}
            average = {}
            for region in ("US", "CN", "all"):
                key = net.areas.index(region) if region != "all" else slice(None)
                row[region] = pct(delivered[key].sum() / base_demand[key].sum())
                average[region] = pct(cumulative[key].sum() / (tick * base_demand[key].sum()))
            results.append({"round": tick, "orders_pct": row, "mean_to_date_pct": average})
        cap = following
    return {
        "series": results,
        "outside_cover_pct_intermediate_orders": {
            region: pct(
                reserve[net.areas.index(region)] / (rounds * needed[net.areas.index(region)].sum())
            )
            for region in ("US", "CN")
            if needed[net.areas.index(region)].sum() > 0
        },
    }


def cases(net):
    result = {}
    for name, keep in {
        "two_way": shock(net),
        "outside_25": shock(net, interdiction=0.25),
        "joint": shock(net, interdiction=0.25, withhold=0.25),
    }.items():
        rows = {}
        for floor in (0.0, 0.001, 0.01):
            for release in (False, True):
                rows[f"{floor}_{int(release)}"] = path(net, keep, floor=floor, release=release)
            for tag, priority, bank in (
                ("bank", 0, True),
                ("half", 0.5, False),
                ("first", 1, False),
                ("first_bank", 1, True),
            ):
                rows[f"{floor}_{tag}"] = path(net, keep, floor=floor, priority=priority, bank=bank)
        result[name] = rows
    return result
