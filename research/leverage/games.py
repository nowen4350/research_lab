"""Synthetic subgames. These examples never estimate national payoffs or event probabilities."""

from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Game:
    resolve: int = 4
    local_value: int = 2
    support: int = 2
    benefit: int = 8
    cost: int = 3
    solo: int = 3
    penalty: int = 4


def pick(returns):
    """First item wins equal payoffs, as in the Lean examples."""
    return max(range(len(returns)), key=returns.__getitem__)


def branch(game, backed, pressure):
    holds = pressure <= game.local_value + backed * game.support
    deal = (not holds) * game.benefit - game.cost
    force = game.solo - backed * game.penalty
    return (0, deal, force)


def observed(game, burden, pressure):
    return pick(branch(game, burden <= game.resolve, pressure))


def hidden(game, pressure, yes, total):
    if not 0 <= yes <= total or not total:
        raise ValueError("Invalid belief")
    no_row = branch(game, False, pressure)
    yes_row = branch(game, True, pressure)
    expected = [(total - yes) * x + yes * y for x, y in zip(no_row, yes_row, strict=True)]
    return {
        "action": pick(expected),
        "values_times_denominator": expected,
        "with_information_times_denominator": (total - yes) * max(no_row) + yes * max(yes_row),
    }


def contract(slots, other, fee):
    """Unit input cost one. Fee is in the production budget, access settles later."""
    x = min(slots, 14 - fee)
    y = min(other, 14 - fee)
    a, b = 2 * x - fee, y - fee
    outside = max(0, b)
    rent = max(0, a - outside - 2)
    return {"units": [x, y], "buyer": outside, "seller": rent, "total": max(outside, a - 2)}


def release(firm, rival):
    base, competition, adoption, diversion = firm
    conditional = base + bool(rival) * competition
    return pick([0, conditional, conditional + adoption - diversion])


def fixed(first, second):
    return [
        [i, j]
        for i, j in product(range(3), repeat=2)
        if i == release(first, j) and j == release(second, i)
    ]


def dispute(resolve, sunk, loss, cost, backed, declined, keep_backed, keep_declined):
    """Backward induction over terminal actions, receiver response and initial entry."""
    alternatives = {}
    for choice, value, carry in ((True, backed, keep_backed), (False, declined, keep_declined)):
        payoffs = [
            (value - cost + k * carry, choice * resolve - sunk - k * loss, k) for k in (False, True)
        ]
        # On a tie the sender ends the dispute.
        alternatives[choice] = max(payoffs, key=lambda v: v[0])
    support = max(alternatives, key=lambda b: alternatives[b][1])
    benefit, _, keeps = alternatives[support]
    enters = benefit > backed
    return {
        "starts": enters,
        "backing_if_started": support,
        "backing": support or not enters,
        "continued": enters and keeps,
        "loss_if_started": [sunk + row[2] * loss for row in alternatives.values()],
        "realized_loss": sunk + keeps * loss if enters else 0,
    }


def compare(game, p, retained=-1):
    backed, declined = (max(branch(game, b, p)) for b in (True, False))
    case = dispute(game.resolve, 9, 5, 2, backed, declined, 3, retained)
    return {
        "local_burden": p,
        "retained": retained,
        "continuations": [backed, declined],
        **case,
        "action": pick(branch(game, case["backing"], p)),
    }


def check_disputes():
    total = 0
    for r, s, loss, k, b, d, u, v in product(
        range(3), (0, 9), range(4), range(4), (-1, 0, 2), range(-1, 5), (-1, 0, 1, 3), (-1, 0, 2)
    ):
        row = dispute(r, s, loss, k, b, d, u, v)
        switch = u > 0 and v <= 0 and r < loss
        if (
            row["backing_if_started"] == switch
            or row["backing"] == (switch and k < d - b)
            or (not row["backing"] and row["realized_loss"] != s)
            or (not switch and row["starts"] != (k < max(0, u)))
        ):
            raise ValueError("Relief cutoff mismatch")
        total += 1
    return total


def scenarios():
    game = Game()
    substitutes = (3, -5, 2, 4)
    complements = (-4, 6, 1, 2)
    return {
        "conditional_pressure": [compare(game, p) for p in (2, 3, 5)] + [compare(game, 3, 1)],
        "access": [
            {"capacities": [x, y], "at_fee_4": contract(x, y, 4), "at_fee_0": contract(x, y, 0)}
            for x, y in ((14, 11), (11, 14), (10, 10))
        ],
        "known_support": {
            "actions": ["wait", "seek deal", "force"],
            "costs": [4, 5],
            "by_pressure": {str(p): [observed(game, e, p) for e in (4, 5)] for p in (2, 3, 5)},
        },
        "unknown_support": {
            "pressure": 3,
            "denominator": 8,
            "by_backing_numerator": {str(k): hidden(game, 3, k, 8) for k in (0, 4, 5, 6, 8)},
        },
        "policy": {
            "actions": ["hosted", "conditional", "permissive"],
            "substitutes": fixed(substitutes, substitutes),
            "complements": fixed(complements, complements),
            "changed_diversion": [release((3, 0, 2, d), False) for d in (1, 4)],
        },
    }


def check():
    """Small integer grids validate formulas via independent best-response comparisons."""
    choices = signals = pricing = licenses = 0
    for gain, cost, solo, penalty in product(range(4), range(3), range(-2, 5), range(5)):
        game = Game(benefit=gain, cost=cost, solo=solo, penalty=penalty)
        for p in (2, 3, 5):
            d0 = branch(game, False, p)[1]
            d1 = branch(game, True, p)[1]
            previous = None
            for k in range(9):
                result = hidden(game, p, k, 8)
                force = penalty * k < 8 * solo and k * (penalty - d0 + d1) < 8 * (solo - d0)
                correct = force == (result["action"] == 2)
                info = result["with_information_times_denominator"]
                if not correct or info < max(result["values_times_denominator"]):
                    raise ValueError("Support threshold or information bound")
                if previous is False and force and penalty >= d0 - d1:
                    raise ValueError("Unexpected direction")
                previous = force
                choices += 1
        for e in range(3, 7):
            last = False
            for p in range(7):
                now = observed(game, e, p) != 2
                if last and not now:
                    raise ValueError("Bad pressure response")
                last = now
                signals += 1
    for x, y, f in product(range(8, 17), range(8, 17), range(6)):
        r = contract(x, y, f)
        a, b = r["units"]
        exhaustive = max([0] + [p - 2 for p in range(32) if 2 * a - f - p >= max(0, b - f)])
        if r["seller"] != exhaustive or r["buyer"] + exhaustive != r["total"]:
            raise ValueError("Pricing identity")
        pricing += 1
    for base, competition, adoption, diversion in product(range(-3, 4), repeat=4):
        firm = (base, competition, adoption, diversion)
        for r in range(3):
            net = base + competition * bool(r)
            action = release(firm, r)
            if (action != 0) != (net + max(0, adoption - diversion) > 0) or (action == 1) != (
                net > 0 and adoption <= diversion
            ):
                raise ValueError("Release choice")
            licenses += 1
    return {
        "relief": check_disputes(),
        "beliefs": choices,
        "pressure": signals,
        "offers": pricing,
        "licenses": licenses,
    }
