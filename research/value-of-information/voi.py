"""Small finite investigations. A policy sees only the answers it has paid for."""

import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from pathlib import Path
from random import Random

# Small case files stay with the experiment. The shipment model is shared data.
HERE = Path(__file__).resolve().parent
CASES = {
    "patient": HERE / "cases/patient.json",
    "rounding": HERE / "cases/rounding.json",
    "supply": HERE.parents[1] / "data/supply-chain/supply.json",
}

type Amount = int | Fraction


@dataclass(frozen=True)
class World:
    weight: int
    answers: dict[str, str]
    utility: dict[str, Amount]


@dataclass(frozen=True)
class State:
    remaining: int
    seen: frozenset[tuple[str, str]] = frozenset()

    def observe(self, question: str, result: str) -> "State":
        return State(self.remaining - 1, self.seen | {(question, result)})


type Policy = Callable[[State], str]
type Values = dict[str, Fraction]


@dataclass(frozen=True)
class Problem:
    costs: dict[str, Amount]
    worlds: tuple[World, ...]

    @classmethod
    def load(cls, path: Path) -> "Problem":
        data = json.loads(path.read_text(), parse_float=Fraction)
        if not isinstance(data, dict) or set(data) != {"costs", "worlds"}:
            raise ValueError("A case must contain costs and worlds")
        if not isinstance(data["worlds"], list):
            raise ValueError("worlds must be an array")
        return cls(data["costs"], tuple(World(**row) for row in data["worlds"]))

    def __post_init__(self):
        if not isinstance(self.costs, dict) or any(
            not isinstance(w.answers, dict) or not isinstance(w.utility, dict) for w in self.worlds
        ):
            raise ValueError("costs, answers and utility must be mappings")
        if not self.worlds or not self.worlds[0].utility:
            raise ValueError("Need at least one world and one terminal decision")
        decisions = self.worlds[0].utility.keys()
        if decisions & self.costs.keys():
            raise ValueError("Question and decision names must be distinct")
        if any(type(c) not in (int, Fraction) or c < 0 for c in self.costs.values()):
            raise ValueError("Use nonnegative costs in utility units")
        for w in self.worlds:
            if type(w.weight) is not int or w.weight <= 0:
                raise ValueError("Weights must be positive integers")
            if w.answers.keys() != self.costs.keys() or w.utility.keys() != decisions:
                raise ValueError("Every world must cover the same questions and decisions")
            if not all(isinstance(a, str) for a in w.answers.values()):
                raise ValueError("Each answer must be a string")
            if any(type(u) not in (int, Fraction) for u in w.utility.values()):
                raise ValueError("Utilities must be numbers")

    def given(self, evidence: dict[str, str]) -> "Problem":
        """Condition on already observed answers. Past costs are sunk."""
        if not evidence.keys() <= self.costs.keys():
            raise ValueError("Unknown question in evidence")
        costs = {q: c for q, c in self.costs.items() if q not in evidence}
        worlds = tuple(
            World(w.weight, {q: w.answers[q] for q in costs}, w.utility)
            for w in self.worlds
            if evidence.items() <= w.answers.items()
        )
        if not worlds:
            raise ValueError("Evidence is impossible under this model")
        return Problem(costs, worlds)

    def actions(self, state: State) -> tuple[str, ...]:
        # Offer stopping first, so an exact tie never triggers an unnecessary query.
        decisions = tuple(self.worlds[0].utility)
        if state.remaining <= 0:
            return decisions
        seen = dict(state.seen)
        return decisions + tuple(q for q in self.costs if q not in seen)


def action_values(problem: Problem) -> Callable[[State], Values]:
    """Return a cached Bellman solver. Values include future costs, excluding past ones."""

    @cache
    def scores(state: State) -> Values:
        possible = [w for w in problem.worlds if state.seen <= w.answers.items()]
        total = sum(w.weight for w in possible)
        if not total:
            raise ValueError("Evidence is impossible under this model")
        values: Values = {}
        for action in problem.actions(state):
            if action not in problem.costs:
                payoff = sum(w.weight * w.utility[action] for w in possible)
                values[action] = Fraction(payoff, total)
                continue
            mass = Counter()
            for w in possible:
                mass[w.answers[action]] += w.weight
            future = sum(
                weight * max(scores(state.observe(action, answer)).values())
                for answer, weight in mass.items()
            )
            values[action] = future / total - problem.costs[action]
        return values

    return scores


def planner(problem: Problem, *, greedy: bool = False) -> Policy:
    """Exact finite-horizon planning, or repeated one-question lookahead."""
    scores = action_values(problem)

    def choose(state: State) -> str:
        if greedy and state.remaining > 1:
            state = State(1, state.seen)
        values = scores(state)
        return max(values, key=values.__getitem__)

    return choose


def episode(
    problem: Problem, world: World, budget: int, choose: Policy
) -> Iterator[tuple[State, str, Amount, State | None]]:
    """Yield visible state, chosen action, reward and next state. None ends the episode."""
    if budget < 0:
        raise ValueError("Question budget cannot be negative")
    state = State(budget)
    while True:
        action = choose(state)
        if action not in problem.actions(state):
            raise ValueError(f"Unavailable action {action!r}")
        if action in world.utility:
            yield state, action, world.utility[action], None
            return
        after = state.observe(action, world.answers[action])
        yield state, action, -problem.costs[action], after
        state = after


@dataclass(frozen=True)
class Score:
    net: Fraction
    cost: Fraction
    questions: Fraction
    paths: dict[tuple[str, ...], Fraction]


def evaluate(problem: Problem, budget: int, policy: Policy) -> Score:
    """Replay a fixed policy in every world. Never use a training reward as its score."""
    reward = cost = count = Fraction(0)
    paths = Counter()
    for world in problem.worlds:
        path = []
        for _, action, r, after in episode(problem, world, budget, policy):
            reward += world.weight * r
            if after is None:
                path.append(action)
            else:
                path.append(f"{action}={world.answers[action]}")
                cost -= world.weight * r
                count += world.weight
        paths[tuple(path)] += world.weight
    total = sum(paths.values())
    return Score(
        reward / total,
        cost / total,
        count / total,
        {path: Fraction(n, total) for path, n in paths.items()},
    )


def learn(problem: Problem, budget: int, episodes: int, seed: int) -> Policy:
    """Tabular Q-learning from sampled episodes, with no access to the planner's scores."""
    if episodes < 1:
        raise ValueError("Training needs at least one episode")
    rng = Random(seed)
    q = defaultdict(float)
    visits = Counter()

    def act(state: State) -> str:
        return max(problem.actions(state), key=lambda a: q[state, a])

    def explore(state: State) -> str:
        return rng.choice(problem.actions(state)) if rng.random() < 0.3 else act(state)

    weights = [w.weight for w in problem.worlds]
    for _ in range(episodes):
        world = rng.choices(problem.worlds, weights=weights)[0]
        for state, action, reward, after in episode(problem, world, budget, explore):
            key = state, action
            visits[key] += 1
            future = 0.0 if after is None else q[after, act(after)]
            q[key] += (float(reward) + future - q[key]) / visits[key] ** 0.8
    return act
