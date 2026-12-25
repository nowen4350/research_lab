"""Input purchases weighted by source and final buyer. Not probabilities about a firm."""

import numpy as np


def pct(value):
    return round(float(value) * 100, 5)


def trace(a, hit, *, barrier=None, steps=180, tol=1e-12):
    """First visit to hit. Truncate only if all remaining mass is negligible.

    a[i,j] is the fraction of node j's budget paid to upstream industry i.
    A missing column share terminates a path, as do first visits to hit.
    barrier blocks hit visits from the specified immediate buyer.
    """
    if np.min(a) < 0 or np.max(a.sum(axis=0)) > 1 + tol:
        raise ValueError("Use a nonnegative, column substochastic matrix")
    stop = np.zeros(a.shape[0], bool)
    stop[hit] = True
    first = a[stop].sum(axis=0)
    if barrier is not None:
        first[barrier] = 0
    first[stop] = 1
    mass = stop.astype(float)
    residual = np.ones(len(first))
    residual[stop] = 0
    # Propagate both directions of the bound. Do not count visits twice.
    for step in range(1, steps + 1):
        gain = a.T @ np.where(stop, 0.0, mass)
        mass = first + np.where(stop, 0, gain)
        residual = a.T @ residual
        residual[stop] = 0
        if residual.max() < tol:
            return mass, step, float(residual.max())
    raise ArithmeticError("Unresolved weight on nonabsorbing paths")


def demand_trace(net, sources, customers):
    """One triple is direct final, remaining indirect and remaining third paths."""
    a = net.ratios()
    out = {}
    for seller, consumer in zip(sources, customers, strict=True):
        i = net.areas.index(seller)
        j = net.areas.index(consumer)
        hit = net.positions(seller)
        buyer = net.positions(consumer)
        mass, n, rem = trace(a, hit)
        other, _, _ = trace(a, hit, barrier=buyer)
        sections = {
            "all": np.ones(net.s, bool),
            "goods": net.goods,
            "electrical": np.array([k == "C27" for k in net.sectors]),
            "machinery": np.array([k == "C28" for k in net.sectors]),
        }
        final = net.final[:, :, j, :].sum(axis=-1)
        by = {}
        for group, mask in sections.items():
            f = (final * mask[None, :]).ravel()
            norm = f.sum()
            direct = f[hit].sum()
            any_visit = f @ mass
            third = f @ other - direct
            domestic_step = any_visit - direct - third
            if min(direct, third, domestic_step) < -1e-5 or any_visit > norm + 1e-5:
                raise ValueError("Invalid partition")
            by[group] = {
                "direct_final": pct(direct / norm),
                "via_domestic_buyer": pct(domestic_step / norm),
                "via_foreign_buyer": pct(third / norm),
                "any": pct(any_visit / norm),
            }
        # Export sales at risk. Domestic content ends at first border crossing.
        # This calculation faces the opposite way to a household purchase test.
        domestic = a[hit, hit]
        exports = net.trade[i, :, j]
        needed = np.linalg.solve(np.eye(net.s) - domestic, exports)
        if (needed > net.output[i] + 1e-5).any() or needed.min() < -1e-7:
            raise ValueError("Gross exposure cannot exceed positive production")
        paid = np.maximum(net.output[i] - net.use[i].sum(axis=0), 0)
        fraction = np.divide(needed, net.output[i], out=np.zeros_like(needed), where=net.active[i])
        wages = net.other[0, i]
        out[f"{seller}_to_{consumer}"] = {
            "ordered_final_pct": by,
            "intermediate_share_pct": pct(net.z[i, :, j, :].sum() / net.use[j].sum()),
            "share_seller_positive_sales_pct": pct(exports.sum() / net.output[i].sum()),
            "domestic_gross_requirement_pct": pct(needed.sum() / net.output[i].sum()),
            "positive_primary_requirement_pct": pct(paid @ fraction / paid.sum()),
            "labor_compensation_weight_pct": pct(wages @ fraction / wages.sum()),
            "max_residual_ppb": round(rem * 1e9, 6),
            "rounds": n,
        }
    return out
