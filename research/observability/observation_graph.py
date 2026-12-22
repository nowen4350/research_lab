"""Compile a small finite Bayesian network into the lab's exact decision planner."""

import math
import sys
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from graphlib import TopologicalSorter
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "value-of-information"))
from voi import Problem, State, World, action_values

type Value = int | str
type Law = Callable[..., Mapping[Value, int]]


@dataclass(frozen=True)
class Node:
    parents: tuple[str, ...]
    law: Law
    source: str
    cost: Fraction | int | None = None


def enumerate_states(nodes: dict[str, Node], evidence: dict[str, Value], limit=100000):
    """Only observable nodes can be conditioned on. Keep joint mass until normalization."""
    if not evidence.keys() <= {k for k, n in nodes.items() if n.cost is not None}:
        raise ValueError("unknown or hidden observation")
    for name, node in nodes.items():
        if not node.source.strip() or not name or not set(node.parents) <= nodes.keys():
            raise ValueError(f"missing source, name or parent at {name}")
        if node.cost is not None and (type(node.cost) not in (Fraction, int) or node.cost < 0):
            raise ValueError("costs must be nonnegative rational numbers")
    order = tuple(TopologicalSorter({k: n.parents for k, n in nodes.items()}).static_order())
    active = [({}, Fraction(1))]
    for name in order:
        node = nodes[name]
        following = []
        for row, mass in active:
            weights = node.law(*(row[p] for p in node.parents))
            if not weights or any(
                type(x) not in (int, str) or type(w) is not int or w <= 0
                for x, w in weights.items()
            ):
                raise ValueError(f"invalid outcomes or weights at {name}")
            total = sum(weights.values())
            for value, weight in weights.items():
                if name in evidence and (
                    type(evidence[name]) is not type(value) or evidence[name] != value
                ):
                    continue
                if len(following) >= limit:
                    raise ValueError("state limit exceeded")
                following.append(({**row, name: value}, mass * weight / total))
        if not following:
            raise ValueError(f"impossible evidence at {name}")
        active = following
    return active


def decide(nodes, target, evidence, budget, utility):
    """Return posterior, immediate action and net gain by first observation."""
    if target not in nodes or type(budget) is not int or budget < 0:
        raise ValueError("invalid target or observation budget")
    states = enumerate_states(nodes, evidence)
    costs = {k: n.cost for k, n in nodes.items() if n.cost is not None and k not in evidence}
    scale = math.lcm(*(m.denominator for _, m in states))
    posterior = Counter()
    worlds = []
    for row, mass in states:
        weight = int(mass * scale)
        posterior[row[target]] += weight
        # repr keeps a categorical "1" distinct from integer 1.
        worlds.append(World(weight, {k: repr(row[k]) for k in costs}, utility(row[target])))
    solve = action_values(Problem(costs, tuple(worlds)))
    initial = State(budget)
    scores = solve(initial)
    stop = max((k for k in scores if k not in costs), key=scores.get)
    best = max(scores, key=scores.get)
    total = posterior.total()
    branches = []
    if best in costs:
        answers = Counter()
        for (row, _), world in zip(states, worlds, strict=True):
            answers[row[best]] += world.weight
        for answer, mass in answers.items():
            follow = solve(initial.observe(best, repr(answer)))
            branches.append(
                dict(
                    answer=answer,
                    probability=Fraction(mass, total),
                    next=max(follow, key=follow.get),
                )
            )
    return dict(
        branches=branches,
        states=len(states),
        posterior={v: Fraction(w, total) for v, w in posterior.items()},
        stop=stop,
        utility=scores[stop],
        choice=best,
        gain=scores[best] - scores[stop],
        gains={k: v - scores[stop] for k, v in scores.items() if k in costs},
    )
