"""Month-by-month service envelopes and sensitivity to missing unique inputs."""

import numpy as np
from market_allocation import domestic, shock
from mobilize import caps
from origin_trace import pct


def service_path(net, keep, country, *, months=12, cover=0, lag=0, capacity=0, extra=0):
    """Initial stocks cover complete lost-goods months and cannot cover services.

    Capacity and foreign relief rise in four equal steps *after* the lag.
    Use each unit of stock once, drawing before the first expanded orders.
    At the tail, do not carry unmet final uses forward.
    """
    if not (0 <= cover <= lag and lag >= 0 and min(capacity, extra) >= 0 and months > 0):
        raise ValueError("Use stocks before incremental supplies")
    periods = []
    for m in range(1, months + 1):
        ramp = min(1, max(0, (m - lag) / 4))
        buf = min(1, max(0, cover - (m - 1)))
        periods.append(
            caps(net, country, keep, capacity=1 + ramp * capacity, extra=ramp * extra, buffer=buf)
        )
    return {
        k: {
            "periods": [f[k] for f in periods],
            "average_pct": round(sum(p[k] for p in periods) / months, 5),
        }
        for k in ("aggregate", "basket")
    }


def fragility(net, country, keep, *, target=0.9):
    """Reverse stress. What common extra derating of factories breaks the floor?

    The shock is exogenous. No data identify the fraction of factories affected.
    Unchanged third-party export commitments might fail before the final target.
    """
    manufacturing = np.array([k.startswith("C") for k in net.sectors], bool)

    def evaluate(loss):
        s = np.where(manufacturing, 1 - loss, 1.0)
        try:
            sol, scale = domestic(net, keep, country, shape="aggregate", scale=s)
        except ValueError as exc:
            if "infeasible" in str(exc):
                return None
            raise
        return sol.level / scale

    lo, hi = 0.0, 1.0
    initial = evaluate(lo)
    if initial is None or initial < target:
        raise ValueError("Already below target")
    high = evaluate(hi)
    if high is not None and high >= target:
        raise ValueError("No crossing")
    for _ in range(17):
        mid = (lo + hi) / 2
        y = evaluate(mid)
        if y is None or y < target:
            hi = mid
        else:
            lo = mid
    high = evaluate(hi)
    checks = {}
    for p in (0, 5, 10, 15, 25, 50):
        r = evaluate(p / 100)
        checks[str(p)] = None if r is None else pct(r)
    return {
        "manufacturing_derating_pct_bracket": [pct(lo), pct(hi)],
        "upper_reason": "outside_commitments" if high is None else "below_target",
        "target_pct": pct(target),
        "maximum_final_pct": checks,
    }


def schedules(net):
    scenarios = {"direct": shock(net), "additional": shock(net, interdiction=0.25)}
    flags = {
        "no_buffer": {},
        "one_month": {"cover": 1, "lag": 1},
        "early_expansion": {"cover": 1, "lag": 2, "extra": 0.10, "capacity": 0.10},
        "late_expansion": {"cover": 1, "lag": 8, "extra": 0.10, "capacity": 0.10},
    }
    return {
        f"{country}_{name}": {
            "paths": {k: service_path(net, route, country, **v) for k, v in flags.items()},
            "reverse": fragility(net, country, route),
        }
        for name, route in scenarios.items()
        for country in (("US", "CN") if name == "direct" else ("US",))
    }
