"""Post-primary challenges, run only after checking both prediction receipts."""

import numpy as np
from tariff_game_decision import ERRORS
from tariff_game_fit import menu
from tariff_game_policy import exchange_gains, support
from tariff_game_score import contrast, loss, metrics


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
    }
