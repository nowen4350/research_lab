"""Post-primary challenges, run after checking all prediction receipts."""

import numpy as np
from scipy.optimize import minimize
from tariff_game_decision import ERRORS
from tariff_game_fit import design, fit, likelihood, menu, splits
from tariff_game_lottery import lotteries
from tariff_game_milp import verify
from tariff_game_model import Game, continuation
from tariff_game_package import package
from tariff_game_policy import exchange_gains, support
from tariff_game_score import contrast, loss, metrics


def restarts(main):
    """Check the two primary fits with BFGS from three dispersed starts.

    Compare penalized training objectives and held indices only. Never select
    a fit by its test performance or replace the original locked predictions.
    """
    data, y = menu(main["rows"]), np.asarray(main["labels"])
    indices = main["indices"]["sector"]
    rng = np.random.default_rng(301)
    changes = []
    for train, test in splits(data, "sector"):
        x = design(data.x, train)
        terms = continuation(Game(), data.vulnerability[train], data.pressure[train])
        for name, offset in (("family", 0), ("game", terms.offset(data.prior[train]))):
            args = (x[train], y[train], data.family[train], offset)
            original, _ = fit(*args, shared=True)
            locked = np.asarray(indices[name])[test]
            if not np.array_equal(x[test] @ original, locked):
                raise ValueError("Original optimum not reproduced")
            objective = likelihood(*args, shared=True, penalty=0.005)
            base = objective(original.ravel())[0]
            for sign in (-1, 0, 1):
                start = rng.normal(scale=0.35, size=original.size)
                start[:2] = 2.8 * sign
                candidate = minimize(
                    objective,
                    start,
                    jac=True,
                    method="BFGS",
                    options={"gtol": 1e-8, "maxiter": 1000},
                )
                if not candidate.success:
                    raise ValueError("Failed optimizer cross-check", candidate.message)
                index = x[test] @ candidate.x.reshape(-1, 2)
                changes.append(
                    (
                        abs(candidate.fun - base),
                        np.max(abs(index - locked)),
                        np.max(abs(candidate.jac)),
                    )
                )
    if len(changes) != 30:
        raise ValueError("Incomplete optimizer cross-check")
    gaps = np.max(changes, axis=0)
    return {
        "checks": len(changes),
        "max_objective_gap": gaps[0],
        "max_index_gap": gaps[1],
        "max_gradient": gaps[2],
    }


def combined(costs, families):
    """A fixed pair must work for both reward rules and every family priority."""
    robust = np.minimum(*(exchange_gains(costs[:, :, j], families)[1] for j in (0, 1)))
    return {
        "products": len(costs),
        "pairs": len(robust),
        "minimum_at_best_pair": robust.max(),
        "positive": int((robust > 0).sum()),
        "positive_with_error": {str(e): int((robust > 4 * e).sum()) for e in ERRORS},
    }


def crossing(costs):
    """Delay feasibility for the basket before learning priorities, by high weight."""
    mean = costs.mean(axis=0)
    lo, hi = mean[:, :, 0] + mean[:, :, 2] - 2 * mean[:, :, 1]
    return {
        name: {"low": a, "high": b, "zero_at": a / (a - b) if a * b < 0 else None}
        for name, a, b in zip(("responsive", "frozen"), lo, hi, strict=True)
    }


def evaluate(main, extra):
    rows = main["rows"]
    data, y = menu(rows), np.array(main["labels"])
    old = {k: np.array(v).mean(axis=1) for k, v in main["predictions"]["sector"].items()}
    new = {k: np.array(v) for k, v in extra["forecast"].items()}
    moves = {k: abs(new[k][:, 0] - old["broad"][:, 0]) for k in ("hidden", "imperfect")}
    complete = np.array([not r["change"][-2] for r in rows])
    delayed = data.pressure == 0.5
    above = np.array([r["reverse"][1] for r in rows], dtype=float)[delayed] >= 0.75
    cost = np.array(main["costs"]["sector"]["game"])
    target = data.family[delayed]
    # Heterogeneous rewards let the adverse rule be picked by product.
    # At a given action that is exactly the higher continuation cost.
    heterogeneous = np.repeat(cost.max(axis=2, keepdims=True), 2, axis=2)
    packages = {}
    checks = 0
    for name, block, family in (
        ("common", cost, target),
        ("above", cost[above], target[above]),
        ("within", cost, target),
        ("heterogeneous", heterogeneous, target),
    ):
        within = name == "within"
        packages[name] = package(block, family, within=within)
        checks += verify(block, family, packages[name], within=within)
    return {
        "models": {k: metrics(p, y) for k, p in new.items()},
        "matched": {
            k: contrast(loss(new[k + "_family"], y) - loss(new[k + "_game"], y), data.chapter)
            for k in ("rules", "value")
        },
        "complete": {
            "n": int(complete.sum()),
            "family": loss(old["family"], y)[complete].mean(),
            "game": loss(old["game"], y)[complete].mean(),
        },
        "broad_listing_changes": {k: {"mean": a.mean(), "max": a.max()} for k, a in moves.items()},
        "delay": {
            k: {
                "known": support(np.array(c).reshape(-1, 2, 3)),
                "ex_ante": support(np.array(c).mean(axis=1)),
            }
            for k, c in extra["costs"].items()
        },
        "both_rules": combined(cost, target),
        "both_rules_above": combined(cost[above], target[above]),
        "linked_slack": crossing(cost),
        "reveal": {
            name: reveal(cost[:, :, i], target) for i, name in enumerate(("responsive", "frozen"))
        },
        "packages": packages,
        "lotteries": lotteries(main["costs"]["sector"], target, above),
        "milp_checks": checks,
    }


def reveal(cost, families):
    """How many delayed choices can be rationalized by some shared priorities?

    The error here is favorable (possible support), not uniform support. Lower
    and upper endpoints can expand together by 4e when delay becomes cheaper.
    """
    groups, key = np.unique(families, return_inverse=True)
    a, d, f = cost.transpose(2, 0, 1)
    left, right = 2 * (d - a), 2 * (f - d)
    lower, upper = np.full((len(groups), 2), -np.inf), np.full((len(groups), 2), np.inf)
    worst = np.zeros_like(lower)
    np.maximum.at(lower, key, left)
    np.minimum.at(upper, key, right)
    np.maximum.at(worst, key, (left - right) / 8)
    feasible = worst == 0
    # With a common gain, guess the largest selected lower endpoint, then
    # choose the largest permitted upper endpoint independently per family.
    gap = min(x - np.where(lower <= x, upper, -np.inf).max(axis=1).min() for x in lower.ravel())
    result = {
        "low_only": int((feasible[:, 0] & ~feasible[:, 1]).sum()),
        "high_only": int((~feasible[:, 0] & feasible[:, 1]).sum()),
        "both": int(feasible.all(axis=1).sum()),
        "neither": int((~feasible.any(axis=1)).sum()),
        "free_b_error": worst.min(axis=1).max(),
        "common_b_error": max(0, gap / 8),
        "minimum_exceptions": {},
    }
    for e in (0, *ERRORS):

        def best(allowed):
            count = np.zeros_like(lower, dtype=int)
            np.add.at(count, key, allowed)
            return int(count.max(axis=1).sum())

        free = best(left - right <= 8 * e)
        common = max(best((left <= x) & (right + 8 * e >= x)) for x in left.ravel())
        result["minimum_exceptions"][str(e)] = [len(cost) - free, len(cost) - common]
    return result
