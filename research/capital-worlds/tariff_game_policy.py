"""Aggregate the sealed continuation costs under alternative US menus."""

import numpy as np
from tariff_game_decision import ERRORS, choose, disagreement, interval, joint, reallocate
from tariff_game_fit import menu
from tariff_game_model import ATTEMPT, GAMES, SUCCESS, continuation
from tariff_game_predict import play


def support(costs, *, detail=False):
    """Rows are decision instances, columns responsive and frozen rewards."""
    if not len(costs) or not np.array_equal(costs[:, 0, 1], costs[:, 1, 1]):
        raise ValueError("Need the same observed costs")
    slack = costs[:, :, 0] + costs[:, :, 2] - 2 * costs[:, :, 1]
    visible = slack >= 0
    a, b = visible.T
    result = {
        "n": len(costs),
        "responsive_only": int((a & ~b).sum()),
        "frozen_only": int((~a & b).sum()),
        "both": int((a & b).sum()),
        "neither": int((~a & ~b).sum()),
    }
    if not detail:
        return result
    result["mean_cost"] = costs.mean(axis=0).tolist()
    result["error"] = {}
    for e in ERRORS:
        yes, no = slack >= 4 * e, slack < -4 * e
        result["error"][str(e)] = {
            "support": yes.sum(axis=0).tolist(),
            "reject": no.sum(axis=0).tolist(),
            "opposite": int(((yes[:, 0] & no[:, 1]) | (no[:, 0] & yes[:, 1])).sum()),
        }
    result["nonnegative"] = (visible & (costs[:, :, 2] >= costs[:, :, 1])).sum(axis=0).tolist()
    for outside, label in ((True, "all"), (False, "forced")):
        widths = [disagreement(x, y, outside=outside) for x, y in costs]
        result[label] = {
            "different_for_some_b": sum(int(v > 1e-12) for v in widths),
            "median_width": np.median(widths),
            "different_at_zero": sum(
                int(choose(x, 0, outside=outside) != choose(y, 0, outside=outside))
                for x, y in costs
            ),
            "delay_at_zero": (
                np.array([[choose(c, 0, outside=outside) for c in row] for row in costs]) == 0.5
            )
            .sum(axis=0)
            .tolist(),
        }
    return result


def priority(costs):
    a, d, f = costs.transpose(3, 0, 1, 2)
    possible = a + f >= 2 * d
    common = (d - a).max(axis=1) <= (f - d).min(axis=1)
    return {
        "both_separately": possible.all(axis=1).sum(axis=0).tolist(),
        "at_least_one": possible.any(axis=1).sum(axis=0).tolist(),
        "same_b": common.sum(axis=0).tolist(),
        "weight_high": {
            str(w): support((1 - w) * costs[:, 0] + w * costs[:, 1]) for w in (0.25, 0.75)
        },
    }


def exchange_gains(c, families):
    """Send i to zero and j to immediate. Members of a family share priority."""
    left = c[:, :, 1] - c[:, :, 0]
    right = c[:, :, 1] - c[:, :, 2]
    same = families[:, None] == families[None, :]
    robust = np.where(
        same,
        (left[:, None, :] + right[None, :, :]).min(axis=2),
        left.min(axis=1)[:, None] + right.min(axis=1)[None, :],
    )
    valid = ~np.eye(len(c), dtype=bool)
    expected = left.mean(axis=1)[:, None] + right.mean(axis=1)[None, :]
    return expected[valid], robust[valid]


def linked(c, families):
    """One rule. Retain the shared state of products from the same heading."""
    n = len(c)
    if n < 2:
        raise ValueError("Need two delayed products")
    groups, key = np.unique(families, return_inverse=True)
    grouped = np.zeros((len(groups), 2, 3))
    np.add.at(grouped, key, c / n)
    a, d, f = grouped.transpose(2, 0, 1)
    worst_low = 2 * (d - a).max(axis=1).sum()
    worst_high = 2 * (f - d).min(axis=1).sum()
    slack = a + f - 2 * d
    expected = c.mean(axis=1)
    savings, count = reallocate(expected)

    gains, robust = exchange_gains(c, families)
    return {
        "products": n,
        "families": len(groups),
        "linked_ex_ante": interval(expected.mean(axis=0)),
        "linked_state_slack_range": [slack.min(axis=1).sum(), slack.max(axis=1).sum()],
        "linked_robust": [worst_low, worst_high],
        "individual_ex_ante": joint(expected),
        "individual_robust": joint(c.reshape(-1, 3)),
        "ordered_pairs": len(gains),
        "positive": int((gains > 0).sum()),
        "best": gains.max(),
        "positive_all_states": int((robust > 0).sum()),
        "best_minimum": robust.max(),
        "positive_all_states_with_error": [int((robust > 4 * e).sum()) for e in ERRORS],
        "maximum_total_savings": savings,
        "exchanges": count,
    }


def institution(rows, data, costs):
    early = data.pressure == 1
    delayed = data.pressure == 0.5
    out = {}
    for k, year in enumerate(("2017", "2018")):
        share = np.array([r["reverse"][k] for r in rows], dtype=float)
        large = share >= 0.75
        near = abs(share - 0.75) <= 0.05
        result = {}
        for mask, name in ((early, "early"), (delayed, "delayed")):
            result[name] = [
                int((mask & (share < 0.75)).sum()),
                int((mask & large).sum()),
                int((mask & np.isnan(share)).sum()),
            ]
        for mask, name in ((near, "near"), (~near, "far")):
            present = (early | delayed) & mask & np.isfinite(share)
            result[name] = [int((present & (large == delayed)).sum()), int(present.sum())]
        result["above"] = support(costs[large[delayed]].reshape(-1, 2, 3))
        out[year] = result
    return out


def responses(data, indices):
    """Changed timing alters both the mix of dates and the option to concede."""
    delayed = data.pressure == 0.5
    out = {}
    for label, frozen in (("responsive", None), ("frozen", 0.5)):
        moves = []
        for u in (0, 0.5, 1):
            r = play(data, indices, "game", delayed, u, frozen=frozen)
            terms = continuation(GAMES["game"], data.vulnerability[delayed], u)
            concede = (r.probabilities[:, :, 1:] * terms.concession[:, None, :]).sum(axis=2)
            moves.append(
                {
                    "named": r.probabilities[:, :, 1:].sum(axis=2).mean(),
                    "early": r.probabilities[:, :, 1].mean(),
                    "concede": concede.mean(),
                    "loss": r.cost.mean(),
                }
            )
        out[label] = moves
    return out


def policy(bundle):
    data = menu(bundle["rows"])
    indices = {k: np.array(v) for k, v in bundle["indices"]["sector"].items()}
    delayed = data.pressure == 0.5
    cost = np.array(bundle["costs"]["sector"]["game"])
    if cost.shape != (int(delayed.sum()), 2, 2, 3):
        raise ValueError("Wrong policy dimensions")
    return {
        "products": len(cost),
        "first_window": int(data.first[delayed].sum()),
        "low": support(cost[:, 0], detail=True),
        "high": support(cost[:, 1], detail=True),
        "known": support(cost.reshape(-1, 2, 3), detail=True),
        "ex_ante": support(cost.mean(axis=1), detail=True),
        "priority": priority(cost),
        "sensitivity": {
            scheme + "_" + name: {
                "known": support(np.array(block).reshape(-1, 2, 3)),
                "ex_ante": support(np.array(block).mean(axis=1)),
            }
            for scheme, scenarios in bundle["costs"].items()
            for name, block in scenarios.items()
            if (scheme, name) != ("sector", "game")
        },
        "composition": {
            name: linked(cost[:, :, i], data.family[delayed])
            for i, name in enumerate(("responsive", "frozen"))
        },
        "institutions": institution(bundle["rows"], data, cost),
        "responses": responses(data, indices),
        "information": information(data, indices, bundle["predictions"]["sector"]),
    }


def information(data, indices, predictions):
    """Net burden conditional on buyer type, integrating even failed attempts."""
    out = {}
    p = data.prior[:, None]
    silent = play(data, indices, "no_channel", slice(None), data.pressure)
    for name in ("game", "broad", "full"):
        access = data.first if name == "game" else np.ones_like(data.first)
        r = play(data, indices, name, slice(None), data.pressure)
        if not np.array_equal(r.probabilities, predictions[name]):
            raise ValueError("Reporting regime differs")
        t = r.success_high
        attempts = t / SUCCESS if name != "full" else np.zeros_like(t)
        spend = ATTEMPT * attempts**2 / 2
        high = t * r.load_high + (1 - t) * r.load_silent + spend
        total_high = (2 * p[access]).sum()
        total_low = 2 * int(access.sum()) - total_high
        moves = (r.probabilities - silent.probabilities).mean(axis=1)
        out[name] = {
            "access": int(access.sum()),
            "expected_attempts": (p * attempts).sum() / 2,
            "expected_revelations": (p * t).sum() / 2,
            "mean_prior": p[access].mean(),
            "mean_after_silence": r.posterior[access].mean(),
            "net_high": (p * (high - silent.load_silent))[access].sum() / total_high,
            "net_low": (0.1 * (1 - p) * (r.load_silent - silent.load_silent))[access].sum()
            / total_low,
            "max_move": abs(moves).max(),
            "mean_absolute_listing_move": abs(moves[access, 0]).mean(),
            "listing_move_over_point": int((abs(moves[:, 0]) > 0.01).sum()),
        }
    return out
