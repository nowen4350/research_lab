"""A two-party order changes a third party's outside risk. Exact present values."""

import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path

from license_demand import effective, fmt


@dataclass(frozen=True)
class Market:
    home: Q
    foreign: Q
    cost_speed: Q
    prize: Q = Q(90)
    chance: Q = Q(1, 10)
    filing: Q = Q(13)
    defense: Q = Q(2)
    stake: Q = Q(10)
    backup: Q | None = None
    efficiency: Q = Q(1)
    receipt: Q = Q(2)
    pledge: Q = Q(0)
    delivered_only: bool = False
    controller: Q = Q(9, 20)
    buyer: Q = Q(107, 20)
    stock: Q = Q(120)
    base: Q = Q(12)
    target: Q = Q(42)

    def __post_init__(self):
        if min(self.home, self.foreign, self.cost_speed) <= 0 or not 0 <= self.chance <= 1:
            raise ValueError("productivity or probability")
        if (
            not 0 <= self.efficiency <= 1
            or min(
                self.receipt,
                self.pledge,
                self.stock,
                self.prize,
                self.defense,
                self.filing,
                self.stake,
                self.base,
                self.target,
            )
            < 0
        ):
            raise ValueError("unavailable transfer or input")
        if self.backup is not None and self.backup < self.stake:
            raise ValueError("holder rejects a sale below own value")


@dataclass(frozen=True)
class Outcome:
    name: str
    loss: Q
    value: Q
    holder: Q


@dataclass(frozen=True)
class Deal:
    units: int
    outcome: Outcome
    gain_home: Q
    gain_foreign: Q
    lower: Q
    upper: Q
    room: Q

    @property
    def feasible(self):
        return self.lower <= self.upper

    @property
    def joint(self):
        return self.gain_home + self.gain_foreign


def common(z):
    return Market(Q(z), Q(z), Q(z))


def ceiling(m):
    _, x, _ = effective(m.stock, 108, m.home, 1)
    return int(x)


def continuation(m, q):
    """The holder can contest or concede. Ties favor contest, the buyer favors peace."""
    if m.foreign * (m.base + q) >= m.target:
        return Outcome("ready", m.prize, m.prize, Q(0))
    choice = Outcome("wait", Q(0), Q(0), Q(0))
    if m.backup is not None and m.prize > m.backup:
        choice = Outcome("buy", m.prize, m.prize - m.backup, m.backup - m.stake)
    resist = m.chance * m.stake + m.defense <= m.stake
    prob = m.chance if resist else Q(1)
    harm = m.stake * prob + (m.defense if resist else Q(0))
    value = m.prize * prob
    future = Outcome(
        "contest" if resist else "yield", value, value - Q(m.filing, m.cost_speed), -harm
    )
    return future if future.value > choice.value else choice


def agreement(m, q):
    if q < 0 or not isinstance(q, int) or q > ceiling(m):
        raise ValueError("outside quantity range")
    absent = continuation(m, 0)
    future = continuation(m, q)
    home = m.controller * q + absent.loss - future.loss
    foreign = m.buyer * q + future.value - absent.value
    secured = q and (not m.delivered_only or future.name == "ready")
    room = m.receipt * q + (m.efficiency * m.pledge if secured else 0)
    return Deal(q, future, home, foreign, max(Q(0), -home), min(room, foreign), room)


def choose(m, proposer="joint"):
    """Observable quantity, enforceable contract, refusal always available. Larger q wins ties."""
    if proposer not in {"joint", "seller", "buyer"}:
        raise ValueError("unknown decision")

    def rank(d):
        match proposer:
            case "joint":
                v = d.joint
            case "seller":
                v = d.gain_home + d.upper
            case "buyer":
                v = d.gain_foreign - d.lower
        return (v, d.units)

    return max((d for q in range(ceiling(m) + 1) if (d := agreement(m, q)).feasible), key=rank)


def intervals(m):
    spans = []
    for q in range(ceiling(m) + 1):
        if agreement(m, q).feasible:
            if spans and spans[-1][-1] + 1 == q:
                spans[-1][-1] = q
            else:
                spans.append([q, q])
    return spans


def row(m):
    d = choose(m)
    e = agreement(m, ceiling(m))
    return [
        fmt(m.home),
        fmt(m.foreign),
        fmt(m.cost_speed),
        ceiling(m),
        intervals(m),
        d.units,
        d.outcome.name,
        fmt(d.outcome.holder),
        fmt(d.joint),
        fmt(d.lower),
        fmt(d.upper),
        fmt(max(0, e.lower - e.upper)),
        choose(m, "seller").units,
        choose(m, "buyer").units,
    ]


def experiments():
    near = common(Q(3, 2))
    inside = common(Q(8, 5))
    quiet = replace(near, filing=Q(100))
    cases = {
        "quiet": quiet,
        "file": near,
        "gap": inside,
        "cheapRemedy": replace(inside, receipt=Q(3)),
        "bond": replace(inside, pledge=Q(3, 20)),
        "conditional": replace(inside, pledge=Q(689, 20), delivered_only=True),
        "shortConditional": replace(inside, pledge=Q(688, 20), delivered_only=True),
        "sameAmount": replace(inside, pledge=Q(689, 20)),
        "allOrders": replace(inside, pledge=Q(1627, 20)),
        "shortAllOrders": replace(inside, pledge=Q(1626, 20)),
        "halfBond": replace(inside, pledge=Q(3, 20), efficiency=Q(1, 2)),
        "cheapFallback": replace(inside, backup=Q(20)),
        "expensiveDefense": replace(inside, defense=Q(10)),
        "noCredit": replace(near, pledge=Q(200), efficiency=Q(0), filing=Q(100)),
        "noSpillover": replace(inside, prize=Q(0)),
        "higherPrize": replace(near, prize=Q(105)),
        "lowerPrize": replace(inside, prize=Q(78)),
        "buyerOnly": replace(inside, home=Q(1)),
        "supplierOnly": replace(inside, foreign=Q(1), cost_speed=Q(1)),
        "stableAccess": replace(inside, stock=Q(240)),
        "growth": replace(inside, stock=Q(240), home=Q(1)),
    }
    return cases


def output():
    points = [
        Q(1),
        Q(27, 20),
        Q(13, 9),
        Q(3, 2),
        Q(27, 17),
        Q(8, 5),
        Q(2),
        Q(3),
        Q(7, 2),
        Q(4),
        Q(6),
    ]
    path = [row(common(z)) for z in points]
    changes = {key: row(m) for key, m in experiments().items()}
    scenarios = {}
    for label, f in {
        "common": lambda z: common(z),
        "USOnly": lambda z: Market(z, 1, 1),
        "buyerOnly": lambda z: Market(1, z, z),
        "constantFiling": lambda z: Market(z, z, 1),
        "constantOrder": lambda z: replace(common(z), home=Q(27, 20)),
        "widerPayments": lambda z: replace(common(z), receipt=Q(3)),
        "peacefulSale": lambda z: replace(common(z), backup=Q(20)),
        "cheapConcession": lambda z: replace(common(z), defense=Q(10)),
    }.items():
        grid = []
        for i in range(100, 401):
            z = Q(i, 100)
            d = choose(f(z))
            if not grid or grid[-1][2] != d.outcome.name:
                grid.append([i, i, d.outcome.name])
            else:
                grid[-1][1] = i
        scenarios[label] = grid
    core = common(1)
    ed = Q(changes["gap"][11])
    prior = Q(changes["quiet"][11])
    low = agreement(common(Q(8, 5)), 14)
    contingent = ed + low.gain_home + low.upper
    uniform = ed + low.joint
    return {
        "columns": [
            "US productivity",
            "buyer productivity",
            "filing multiplier",
            "ceiling",
            "admissible integer intervals",
            "joint choice",
            "continuation",
            "holder payoff",
            "joint increment",
            "least transfer",
            "greatest transfer",
            "gap at ceiling",
            "seller choice",
            "buyer choice",
        ],
        "common": path,
        "changes": changes,
        "gridHundredths": scenarios,
        "certificates": {
            "stakes": [
                fmt(v)
                for v in (
                    core.prize,
                    core.chance.denominator,
                    core.filing,
                    core.defense,
                    core.stake,
                    core.base,
                    core.target,
                    core.controller.numerator,
                    core.controller.denominator,
                    core.buyer.numerator,
                    core.buyer.denominator,
                    core.receipt,
                )
            ],
            "threshold": [27, 17, 7, 2, 13, 9, 33, 34],
            "order": [
                n
                for key in ("quiet", "file", "gap", "bond", "halfBond")
                for n in (changes[key][3], changes[key][5])
            ],
            "short": [ed.numerator, ed.denominator, prior.numerator, prior.denominator],
            "seller": [
                contingent.numerator,
                contingent.denominator,
                uniform.numerator,
                uniform.denominator,
            ],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--build", action="store_true")
    flags.add_argument("--root", type=Path)
    flags.add_argument("--check", action="store_true")
    a = parser.parse_args()
    data = output()
    dest = Path(__file__).with_suffix(".json")
    if a.build:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    elif json.loads(dest.read_text()) != data:
        raise ValueError("Recheck the access game")
    print("Checked 11 joint multipliers, 21 counterfactuals and 8 paths of 301 steps")
