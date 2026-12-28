"""Binary chance and choice trees compiled once for repeated, exact backward induction.

A state is a public fact at an order boundary. Hidden variables that affect decisions
must be represented by a common information state or integrated out before a choice.
This engine does not solve arbitrary information sets.
"""

from dataclasses import dataclass
from fractions import Fraction as F
from math import lcm


@dataclass(frozen=True)
class Node:
    op: str
    x: int
    y: int
    a: int
    b: int
    scale: int


class Stages:
    """Topologically ordered nodes. Leaf rewards are integer payoffs plus an audit count."""

    def __init__(self, states):
        if not states or len(set(states)) != len(states):
            raise ValueError("Need distinct states")
        self.index = {key: i for i, key in enumerate(states)}
        self.nodes = []
        self.seen = {}

    def add(self, node):
        if node not in self.seen:
            self.seen[node] = len(self.nodes)
            self.nodes.append(node)
        return self.seen[node]

    def leaf(self, state, buyer, seller, booked=0):
        if any(type(v) is not int for v in (buyer, seller, booked)):
            raise ValueError("Use integer reward units")
        return self.add(Node("leaf", self.index[state], booked, buyer, seller, 1))

    def branch(self, x, y, *, p=None, player=None):
        if min(x, y) < 0 or max(x, y) >= len(self.nodes):
            raise ValueError("Children must precede a decision")
        dx, dy = self.nodes[x].scale, self.nodes[y].scale
        common = lcm(dx, dy)
        a, b = common // dx, common // dy
        if p is not None:
            if player is not None or not isinstance(p, F) or not 0 <= p <= 1:
                raise ValueError("Invalid conditional probability")
            if p in (0, 1):
                return x if p else y
            n, d = p.as_integer_ratio()
            return self.add(Node("chance", x, y, a * n, b * (d - n), common * d))
        if player not in ("buyer", "seller"):
            raise ValueError("Missing decision owner")
        return self.add(Node(player, x, y, a, b, common))

    def run(self, roots, horizon, keep=()):
        """Exact common denominators, two time layers and selected checkpoints.

        Each layer's common denominator is the previous layer's times base.
        Node factors include local chance probabilities and sibling normalization.
        First arm wins ties. Both players' returns travel together.
        """
        if horizon < 1 or set(roots) != self.index.keys():
            raise ValueError("Need a root for each state and positive depth")
        root = [roots[s] for s in self.index]
        base = lcm(*(self.nodes[i].scale for i in root))
        rescale = [base // self.nodes[i].scale for i in root]
        stage = self.nodes
        out = [(0, 0, 0)] * len(stage)
        prev = [(0, 0, 0)] * len(root)
        actions = [False] * len(stage)
        scale = 1
        choices = {}
        for left in range(1, horizon + 1):
            for k, z in enumerate(stage):
                if z.op == "leaf":
                    v = prev[z.x]
                    out[k] = (v[0] + z.a * scale, v[1] + z.b * scale, v[2] + z.y * scale)
                    continue
                v, w = out[z.x], out[z.y]
                a, b = z.a, z.b
                if z.op == "chance":
                    out[k] = (a * v[0] + b * w[0], a * v[1] + b * w[1], a * v[2] + b * w[2])
                else:
                    who = int(z.op == "seller")
                    actions[k] = a * v[who] >= b * w[who]
                    t, f = (v, a) if actions[k] else (w, b)
                    out[k] = t if f == 1 else (f * t[0], f * t[1], f * t[2])
            prev = [
                (out[k][0] * r, out[k][1] * r, out[k][2] * r)
                for k, r in zip(root, rescale, strict=True)
            ]
            scale *= base
            if left in keep:
                choices[left] = (tuple(actions), tuple(prev), scale)
        return prev, scale, choices


@dataclass(frozen=True)
class Contract:
    families: int = 3
    persist: F = F(4, 5)
    success: F = F(9, 10)
    cost: int = 15
    prices: tuple = (10, 20, 30, 40, 50)
    disclose: bool = False
    downtime: int = 1
    accept_tie: bool = True


def market(c):
    """A bench quotes for each unfamiliar batch. The buyer can run its own trial.

    The observable state contains a mask of characterized families and remaining
    downtime. A common lot change invalidates the entire mask. The specific signs
    need not be retained because the two compensations have identical payoffs.
    """
    if c.families < 1 or c.downtime < 0 or not c.prices or tuple(sorted(set(c.prices))) != c.prices:
        raise ValueError("Invalid families, downtime or fee menu")
    states = [(mask, wait) for mask in range(1 << c.families) for wait in range(c.downtime + 1)]
    dag = Stages(states)
    roots = {}
    offers = {}

    def after(mask, wait, points, fee=0, paid=0):
        def end(m):
            return dag.leaf((m, wait), points - fee, fee - c.cost * paid, paid)

        return dag.branch(end(mask), end(0), p=c.persist)

    def order(mask, wait, i):
        bit = 1 << i
        known = mask | bit
        free = max(0, wait - 1)
        if mask & bit:
            return after(mask, free, 100)
        trial = dag.branch(after(known, free, 100), after(known, free, 0), p=F(1, 2))
        if wait:
            return trial
        # The bench observes the order before quoting. The buyer observes the quote
        # before accepting. Acceptance is binding even if a handling fault follows.
        node = trial
        options = []
        m = known if c.disclose else mask
        for fee in reversed(c.prices):
            paid = dag.branch(
                after(m, c.downtime, 100, fee, 1), after(m, c.downtime, 0, fee, 1), p=c.success
            )
            pair = (paid, trial) if c.accept_tie else (trial, paid)
            respond = dag.branch(*pair, player="buyer")
            node = dag.branch(respond, node, player="seller")
            options.append((fee, node, respond))
        offers[mask, i] = options[::-1]
        return node

    for state in states:
        # Orders are uniform. Combines a uniform distribution using binary lotteries.
        root = order(*state, 0)
        for i in range(1, c.families):
            root = dag.branch(order(*state, i), root, p=F(1, i + 1))
        roots[state] = root
    return dag, roots, offers


def accepted(options, actions, accept_tie):
    for fee, seller, buyer in options:
        if actions[seller]:
            return fee if actions[buyer] == accept_tie else None
    return None


def report(contract, horizon):
    dag, roots, offers = market(contract)
    # Each root at layer h points to continuations at h-1.
    check = {1, 2, 3, 10, horizon}
    prev, scale, log = dag.run(roots, horizon, check)
    b, s, k = prev[dag.index[0, 0]]
    return {
        "orders": horizon,
        "states": len(roots),
        "nodes_per_layer": len(dag.nodes),
        "choice_nodes": sum(n.op in ("buyer", "seller") for n in dag.nodes),
        "buyer_per_order": round(b / (scale * horizon), 6),
        "seller_per_order": round(s / (scale * horizon), 6),
        "booked_share": round(k / (scale * horizon), 6),
        "shipped_share": round((b + s + contract.cost * k) / (scale * horizon * 100), 6),
        "initial_fee_by_horizon": {
            str(h): accepted(offers[0, 0], v[0], contract.accept_tie) for h, v in log.items()
        },
    }
