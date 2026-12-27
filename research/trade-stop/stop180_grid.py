"""Compare matched worlds. The counts in this file have no probability interpretation."""

from dataclasses import replace
from itertools import product

import numpy as np
from stop180_inputs import BRIDGE, GOODS, HORIZON
from stop180_network import Case, Production
from stop180_screen import REFERENCE

# Schedules apply to missing orders, subject to the supplying area's final sales budget.
SUBSTITUTION = {"none": (0, 60), "half": (0.5, 60), "fast": (0.8, 30)}
GRID = {
    "cover": [0.5, 1, 1.5],
    "foreign_cover": [0.5, 1, 1.5],
    "transit": [0, 15, 30],
    "policy": ["proportional", "home", "factories"],
    "sourcing": list(SUBSTITUTION),
    "critical": ["rated", "extended"],
    "threshold": [0, 0.001],
    "match": ["lines", "pool", "independent", "disjoint"],
}
MFG = len(GOODS) - len(BRIDGE)


def pct(path):
    return np.round(100 * (1 - path[:, MFG:].mean(axis=0)), 6).clip(0, 100)


def vector(v):
    return {k: float(round(x, 6)) for k, x in zip(BRIDGE, v, strict=True)}


def table(a):
    # A zero-loss tie never counts as a leader. For tied third places give both
    # a guaranteed ("all ties fit") and a possible ("ties break favorably") rank.
    if a.ndim != 2 or a.shape[1] != len(BRIDGE) or len(a) == 0:
        raise ValueError("Need nonempty cases by sector")
    out = {}
    for col, key in enumerate(BRIDGE):
        v = a[:, col]
        nz = v > 0
        high = (a >= v[:, None]).sum(axis=1)
        low = 1 + (a > v[:, None]).sum(axis=1)
        out[key] = {
            "min_p50_max": [float(round(z, 4)) for z in (v.min(), np.median(v), v.max())],
            "first": int(((high == 1) & nz).sum()),
            "top3": int(((high <= 3) & nz).sum()),
            "possible3": int(((low <= 3) & nz).sum()),
            "over10": int((v > 10).sum()),
            "no_loss": int((v == 0).sum()),
        }
    return {"cases": len(a), "all_zero": int((a.max(axis=1) == 0).sum()), "industries": out}


def differences(cube):
    """Matched changes in magnitude and identity of the highest-loss sector."""
    out = {}
    for axis, (name, levels) in enumerate(GRID.items()):
        t = np.moveaxis(cube, axis, 0).reshape(len(levels), -1, len(BRIDGE))
        peak = t.max(axis=2)
        unique = ((t == peak[:, :, None]).sum(axis=2) == 1) & (peak > 0)
        leader = t.argmax(axis=2)
        paired = unique.all(axis=0)
        span = t.max(axis=0) - t.min(axis=0)
        out[name] = {
            "pairs": len(paired),
            "every_level_unique": int(paired.sum()),
            "leader_changes": int((np.any(leader != leader[0], axis=0) & paired).sum()),
            "median_range_pp": vector(np.median(span, axis=0)),
        }
    return out


def case_of(options):
    options = dict(options)
    fraction, wait = SUBSTITUTION[options.pop("sourcing")]
    return Case(**options, replace=fraction, qualification=wait)


def grid(net, ratings, us, foreign):
    dims = tuple(len(levels) for levels in GRID.values())
    cube = np.empty((*dims, len(BRIDGE)))
    for pos in product(*(range(n) for n in dims)):
        case = case_of({k: values[i] for i, (k, values) in zip(pos, GRID.items(), strict=True)})
        path, _, _ = Production(net, ratings, us, foreign, case).run()
        cube[pos] = pct(path)
    if not np.isfinite(cube).all():
        raise ArithmeticError("Incomplete simulation")
    return {
        "axes": GRID,
        "all": table(cube.reshape(-1, len(BRIDGE))),
        "by_match": {
            name: table(cube[..., m, :].reshape(-1, len(BRIDGE)))
            for m, name in enumerate(GRID["match"])
        },
        "sensitivities": differences(cube),
    }


def run_once(net, ratings, us, foreign, case=REFERENCE, *, units=None, trace=False, opening=None):
    trial = Production(net, ratings, us, foreign, case, china_units=units)
    path, b, extras = trial.run(trace=trace, opening=opening)
    loss = pct(path)
    if not trace:
        return vector(loss)
    if not np.allclose(loss, b[MFG:].sum(axis=1) / HORIZON * 100, rtol=0, atol=1e-6):
        raise ArithmeticError("Unexplained lost time")
    i, j = trial.i, trial.j
    rows = {}
    for k, code in enumerate(BRIDGE, MFG):
        causes = {}
        for row in np.flatnonzero((j == k) & trial.active[:, trial.us]):
            source = i[row]
            if b[k, source] < 1e-7:
                continue
            causes[GOODS[source]] = {
                "days": round(float(b[k, source]), 5),
                "cn_pct": round(float(100 * trial.share[row, trial.us]), 5),
                "input_bp": round(
                    float(1e4 * trial.need[row, trial.us] / trial.orders[k, trial.us]), 5
                ),
                "extra_days": round(float(extras[row]), 5),
            }
        rows[code] = {
            "loss_pct": float(loss[k - MFG]),
            "days": round(float(b[k].sum()), 5),
            "cumulative_days_30_60_90_180": [
                round(float(case.step * (1 - path[: d // case.step, k]).sum()), 4)
                for d in (30, 60, 90, 180)
            ],
            "binding": causes,
        }
    return rows


def comparisons(net, ratings, us, foreign, prior_stock, factors):
    def run(case=REFERENCE, *, units=None, stock=us, abroad=foreign, **kw):
        return run_once(net, ratings, stock, abroad, case, units=units, **kw)

    # No unilateral change in China-origin units can leave a proof of physical loss
    # invariant. Use prices only for transparent, explicitly named counterexamples.
    scale = {k: [v] * len(GOODS) for k, v in (("half_units", 0.5), ("twice_units", 2))}
    for name in ["all", "industrial_parts"]:
        scale[name] = [1] * MFG + [factors[k][name]["conversion"] or 1 for k in BRIDGE]
    sensitivity = {
        "direct": {"scope": "direct"},
        "us_only": {"scope": "us_only"},
        "no_pipeline": {"transit": 0},
        "one_day_lag": {"step": 1},
        "five_day_lag": {"step": 5},
        "half_stock": {"cover": 0.5},
        "more_stock": {"cover": 1.5},
        "no_stock": {"cover": 0},
        "world_thin": {"cover": 0.25, "foreign_cover": 0.25},
        "home": {"policy": "home"},
        "factories": {"policy": "factories"},
        "half": {"replace": 0.5},
        "half_120": {"replace": 0.5, "qualification": 120},
        "fast": {"replace": 0.8, "qualification": 30},
        "pool": {"match": "pool"},
        "independent": {"match": "independent"},
        "disjoint": {"match": "disjoint"},
        "extended": {"critical": "extended"},
        "all_goods": {"critical": "all"},
        "floor": {"threshold": 0.001},
        "floor_us": {"threshold": 0.001, "scope": "us_only"},
        "floor_daily": {"threshold": 0.001, "step": 1},
        "thin_us_only": {"cover": 0.25, "foreign_cover": 0.25, "scope": "us_only"},
        "home_us_only": {"policy": "home", "scope": "us_only"},
        "half_us_only": {"replace": 0.5, "scope": "us_only"},
    }
    out = {k: run(replace(REFERENCE, **kw)) for k, kw in sensitivity.items()}
    out.update({k: run(units=amounts) for k, amounts in scale.items()})
    out.update({"us_stock_2022": run(stock=prior_stock), "foreign_as_us": run(abroad=us)})
    for buyer, source in (("C19", "C27"), ("C29", "C26"), ("C30", "C23")):
        extra = {
            f"{buyer}_{source}_plus{t}": run(opening={(source, buyer): t})[buyer]
            for t in [15, 30, 60, 180]
        }
        out.setdefault("extra_stock_same_others", {}).update(extra)
    return out
