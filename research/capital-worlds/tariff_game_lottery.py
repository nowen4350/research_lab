"""Unknown reward rules before versus after a balanced policy lottery.

Only the continuation costs and the family partition enter. No labels or new
forecasts. An LP proposes marginal action probabilities and adverse weights.
Independent rational checks certify both sides of the reported optimum.
"""

import warnings
from fractions import Fraction

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from tariff_game_bounds import exact_gains, lower, schedules, upper


def matrix(rows, n):
    entries = [(i, j, x) for i, (row, _) in enumerate(rows) for j, x in row.items()]
    i, j, x = zip(*entries, strict=True)
    return coo_matrix((x, (i, j)), shape=(len(rows), n)).tocsr(), np.array([b for _, b in rows])


def propose(gains, key, rule, counts):
    """Solve a restricted game over some numbers of exchanges per draw.

    There are two endpoints per product. Unchanged probability is implicit.
    Each inequality named in rows bounds an expected saving at a particular
    priority and rule. Its shadow price proposes the adverse joint weight.
    """
    n = len(gains)
    h = 1 + key.max()
    equal, limit, bounds = [], [], []

    def variables(*shape, positive=False):
        start = len(bounds)
        bounds.extend([(0 if positive else None, None)] * int(np.prod(shape)))
        return np.arange(start, len(bounds)).reshape(shape)

    x = variables(n, 2, positive=True)
    total = variables(1)[0]
    scenarios = gains.shape[2]
    families = variables(h, scenarios if rule == "common" else 1)
    if rule == "product":
        items = variables(n, 2)
    rows = np.empty((n, 2, scenarios), dtype=int)
    for r in range(scenarios):
        if rule == "common" or r == 0:
            limit.append(({total: 1, **{i: -1 for i in families[:, r]}}, 0))
        for z in range(2):
            by_family = [{families[j, r if rule == "common" else 0]: 1} for j in range(h)]
            for i in range(n):
                gain = dict(zip(x[i], -gains[i, z, r] * 1e4, strict=True))
                if rule == "product":
                    by_family[key[i]][items[i, z]] = -1
                    rows[i, z, r] = len(limit)
                    limit.append(({items[i, z]: 1, **gain}, 0))
                else:
                    rows[i, z, r] = len(limit) + key[i]
                    by_family[key[i]].update(gain)
            if rule != "product" or r == 0:
                limit.extend((row, 0) for row in by_family)

    # Each count has its own transportation constraints. Balancing only the
    # average across all draws would admit infeasible half-swaps on one good.
    mass = variables(len(counts), positive=True)
    choices = variables(len(counts), n, 2, positive=True)
    equal.append(({j: 1 for j in mass}, 1))
    for k, w, y in zip(counts, mass, choices, strict=True):
        for col in y.T:
            equal.append(({w: -k, **{j: 1 for j in col}}, 0))
        for a, b in y:
            limit.append(({w: -1, a: 1, b: 1}, 0))
    for i, j in np.ndindex(x.shape):
        equal.append(({x[i, j]: 1, **{v: -1 for v in choices[:, i, j]}}, 0))

    objective = np.zeros(len(bounds))
    objective[total] = -1
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads")
        solution = linprog(
            objective,
            *matrix(limit, len(bounds)),
            *matrix(equal, len(bounds)),
            bounds=bounds,
            method="highs",
            options={
                "threads": 1,
                "primal_feasibility_tolerance": 1e-9,
                "dual_feasibility_tolerance": 1e-9,
            },
        )
    if not solution.success:
        raise ValueError(solution.message)
    return (
        list(zip(counts, solution.x[mass], solution.x[choices], strict=True)),
        -solution.ineqlin.marginals[rows],
    )


def certify(costs, families, rule, *, single=False):
    """Return a narrow interval containing the true value on the stored floats."""
    if (
        len(costs) < 2
        or costs.ndim != 4
        or costs.shape != (len(families), 2, costs.shape[2], 3)
        or not costs.shape[2]
        or costs.shape[2] % 2
        or (costs.shape[2] != 2 and rule != "common")
        or not np.isfinite(costs).all()
        or not np.array_equal(costs[:, :, ::2, 1], costs[:, :, 1::2, 1])
        or rule not in ("common", "family", "product", "after")
    ):
        raise ValueError("Invalid lottery game")
    _, key = np.unique(families, return_inverse=True)
    if rule == "after":
        # Each product's mechanism may be selected after seeing the draw.
        costs = costs.max(axis=2, keepdims=True).repeat(2, axis=2)
        rule = "common"
    gains = costs[..., 1, None] - costs[..., [0, 2]]
    integer, unit = exact_gains(costs)
    counts = [1] if single else [0, 1]
    while True:
        slices, weights = propose(gains, key, rule, counts)
        bottom = lower(integer, key, rule, schedules(slices), single) / unit
        bound, k = upper(integer, key, rule, weights, single)
        top = bound / unit
        if 0 <= top - bottom < Fraction(1, 10**10):
            return bottom, top
        if bottom > top or k in counts:
            raise ValueError("Could not certify lottery optimum", float(bottom), float(top))
        # A best response to the adverse mixture opens another feasible count.
        counts.append(k)


def value(bounds):
    """Report only digits both bounds imply."""
    a, b = (round(x, 8) for x in bounds)
    if a != b:
        raise ValueError("Uncertain rounded optimum")
    return float(a)


def optimum(costs, families, rule):
    pair = certify(costs, families, rule, single=True)
    full = certify(costs, families, rule)
    # Dividing each schedule into disjoint pairs gives an exchange lottery
    # weighted by the number of exchanges. Each pair exposes four errors.
    return {
        "single_exchange": value(pair),
        "maximum": value(full),
        "critical_error": value([max(0, x / 4) for x in pair]),
    }


def lotteries(scenarios, families, above):
    """No product choices leave the run."""
    costs = np.array(scenarios["game"])
    result = {}
    for name, subset in (("base", slice(None)), ("above", above)):
        result[name] = {
            r: optimum(costs[subset], families[subset], r)
            for r in ("common", "family", "product", "after")
        }
    # A single lottery before the calibration is chosen. Baseline costs can
    # differ between calibrations, but agree within each pair of reward rules.
    info = ("no_channel", "broad", "full")
    price = ("low_ceiling", "high_ceiling", "no_reward")
    result["common_scenarios"] = {}
    for name, extra in (("information", info), ("payoffs", price), ("all", info + price)):
        joint = np.concatenate([costs, *(scenarios[k] for k in extra)], axis=2)
        result["common_scenarios"][name] = optimum(joint, families, "common")
    result["single_by_scenario"] = {
        name: {
            rule: value(certify(np.array(scenarios[name]), families, rule, single=True))
            for rule in ("common", "product", "after")
        }
        for name in info + price
    }
    return result
