"""Stress limits on accepting inputs diverted from other uses. No identified elasticity."""

import numpy as np
from market_allocation import domestic, shock
from origin_trace import pct


def acceptance(net, keep, country, *, floor=0.001, extra=0.10):
    """Product i consumed by industry j: keep up to (1+extra) times surviving use.

    Aggregate class balance continues to bind jointly across all industries.
    Below floor times the buyer's gross output, the class balance alone binds.
    """
    if not 0 <= floor <= 1 or extra < 0 or not np.isfinite(extra):
        raise ValueError("Invalid threshold or extra")
    k = net.areas.index(country)
    use = net.use[k]
    surviving = (net.z[:, :, k, :] * keep[:, :, k, None]).sum(axis=0)
    eligible = (use > 0) & (use >= net.output[k] * floor)
    ratio = np.divide(surviving, use, out=np.ones_like(use), where=eligible)
    scale = np.minimum(1, (1 + extra) * ratio.min(axis=0))
    return scale


def global_limits(net, keep, **params):
    return np.stack([acceptance(net, keep, k, **params) for k in net.areas])


def retention(net, country, keep, *, floor, extra):
    scale = acceptance(net, keep, country, floor=floor, extra=extra)
    sol, total = domestic(net, keep, country, shape="aggregate", scale=scale)
    return sol.level / total


def reverse(net, country, keep, floor, target):
    """Extra acceptance needed to meet target, as a bracket, with no added supply."""

    def reaches(extra):
        return retention(net, country, keep, floor=floor, extra=extra) >= target

    if reaches(0):
        return [0, 0]
    if not reaches(2):
        return None
    lo, hi = 0.0, 2.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if reaches(mid):
            hi = mid
        else:
            lo = mid
    return [pct(lo), pct(hi)]


def grid(net):
    out = {}
    for country, loss in [("US", 0), ("US", 25), ("CN", 0)]:
        k = f"{country}_{loss}"
        keep = shock(net, interdiction=loss / 100)
        levels = {}
        for floor in [0, 0.1, 1]:
            levels[str(floor)] = {
                str(e): pct(retention(net, country, keep, floor=floor / 100, extra=e / 100))
                for e in [0, 10, 25, 50, 100]
            }
            row = list(levels[str(floor)].values())
            if sorted(row) != row:
                raise ValueError("Relaxing a constraint lowered the optimum")
        out[k] = {
            "floor_pct_by_extra_pct": levels,
            "extra_pct_bracket_for_90_at_point_one": reverse(net, country, keep, 0.001, 0.90),
        }
    return out
