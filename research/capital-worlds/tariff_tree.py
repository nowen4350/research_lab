"""A public signal, a hidden current move and a finite tariff bargaining game."""

import argparse
import json
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).parent
RESULTS = HERE / "tree-results.json"
UNIT = 10**12


class State(NamedTuple):
    # Both actors maximize. The second actor's utility is negative disruption.
    sender: tuple[int, int]
    buyer: tuple[int, int]
    target: int = 0
    cover: int = 0


END = State((0, 0), (0, 0))


def enclose(same, a, b, denominator, own, other, scale):
    """Floor the following payoff. Ceil the best pure deviation against the other mix.

    Entries share denominator * scale. Each mix uses denominator scale.
    a and b are the two off-diagonal payoffs in this player's coordinates.
    """

    def arms(diagonal):
        return (other * diagonal + (scale - other) * a, other * b + (scale - other) * diagonal)

    first, second = arms(same[0])
    floor = (own * first + (scale - own) * second) // (denominator * scale * scale)
    high = max(arms(same[1]))
    ceiling = -(-high // (denominator * scale))
    if floor > ceiling:
        raise ArithmeticError("Inverted payoff bounds")
    return floor, ceiling


def fraction(numerator, denominator, unit):
    if not 0 < numerator < denominator:
        raise ValueError("No interior mixture under this calibration")
    return (2 * numerator * unit + denominator) // (2 * denominator)


def step(k, plus, minus, *, likelihood=2, scale=UNIT):
    """One simultaneous move after a public signal surplus k. Integer arithmetic only."""
    a, b = likelihood ** max(0, k), likelihood ** max(0, -k)
    total = a + b
    # Conditional independence given the persistent type, prior 1/2.
    up, down = likelihood * a + b, a + likelihood * b
    denominator = 2 * (up + down)

    def continuation(good, bad):
        # Discount halves the next payoff. Both covered diagonals continue.
        return tuple(up * x + down * y for x, y in zip(good, bad, strict=True))

    us = continuation(plus.sender, minus.sender)
    cn = continuation(plus.buyer, minus.buyer)
    unit = 2 * (1 + likelihood) * scale
    gain_a, gain_b = (total + a) * unit, (total + b) * unit
    loss_a, loss_b = (total + 2 * a) * unit, (total + 2 * b) * unit
    # Each side chooses the mixture that makes the OTHER side indifferent.
    # Proposals use lower endpoints. The bounds test them against both pure moves.
    target = fraction(loss_b + cn[0], loss_a + loss_b + 2 * cn[0], scale)
    cover = fraction(gain_a - us[0], gain_a + gain_b - 2 * us[0], scale)
    return State(
        enclose(us, gain_a, gain_b, denominator, target, cover, scale),
        enclose(cn, -loss_b, -loss_a, denominator, cover, target, scale),
        target,
        cover,
    )


def solve(rounds, *, likelihood=2, scale=UNIT):
    """Retain one layer and three small public-history examples.

    Distinct histories with the same time and signal surplus have identical
    continuation inputs. Both players still get to condition on the full past
    in the deviation bound.
    """
    if not all(type(x) is int and x > 0 for x in (rounds, likelihood, scale)):
        raise ValueError("Positive integer parameters required")
    child = [END] * (rounds + 1)
    examples = {}
    widest = count = 0
    for t in range(rounds - 1, -1, -1):
        layer = []
        for j in range(t + 1):
            k = 2 * j - t
            v = step(k, child[j + 1], child[j], likelihood=likelihood, scale=scale)
            widest = max(widest, v.sender[1] - v.sender[0], v.buyer[1] - v.buyer[0])
            layer.append(v)
            if k == 2 and t in (2, rounds - 1):
                examples[f"after_{t}_surplus_2"] = v._asdict()
        count += len(layer)
        child = layer
    return {
        "rounds": rounds,
        "likelihood": likelihood,
        "scale": scale,
        "states": count,
        "max_gain_units": widest,
        "root": child[0]._asdict(),
        "examples": examples,
    }


def results():
    return {
        "three": solve(3),
        "long": solve(1000),
        "stronger": solve(127, likelihood=3),
        "same_horizon": solve(127),
        "no_learning": solve(127, likelihood=1),
        "rough": solve(127, scale=100),
    }


def validate(data):
    for record in data.values():
        n = record["rounds"]
        if n <= 0 or record["states"] != n * (n + 1) // 2:
            raise ValueError("Incomplete tree")
        for state in (record["root"], *record["examples"].values()):
            for role in ("sender", "buyer"):
                lo, hi = state[role]
                if not 0 <= hi - lo <= record["max_gain_units"]:
                    raise ValueError("Bad payoff enclosure")
            for key in ("target", "cover"):
                if not 0 <= state[key] <= record["scale"]:
                    raise ValueError("Bad mixture")
    if data["long"]["states"] != 500500 or data["long"]["max_gain_units"] > 20:
        raise ValueError("Long-game tolerance exceeded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    data = json.loads(RESULTS.read_text())
    validate(data)
    if args.rebuild and data != json.loads(json.dumps(results())):
        raise ValueError("Rebuild differs")
    print(
        "Checked",
        len(data),
        "games and",
        sum(x["states"] for x in data.values()),
        "states" if args.rebuild else "recorded states",
    )


if __name__ == "__main__":
    main()
