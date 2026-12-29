"""When is an informative tariff date worth its immediate cost?

A repeated decision under a fixed but hidden reward rule. The one-step
inputs are public, rounded outputs of the bargaining game. Only the
listing bit returns to the planner, never the realized payoff.
"""

import argparse
import json
import math
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "bargaining-results.json"
RESULTS = HERE / "learning-results.json"

# Each pair is ordered (responsive, frozen).
Pair = tuple[Q, Q]


@dataclass(frozen=True)
class Experiment:
    immediate: Pair
    zero: Pair
    listed_now: Pair
    listed_zero: Pair
    listed_wait: Pair

    def dominance(self) -> tuple[Q, Q]:
        """A lottery over immediate and wait can reproduce the zero report."""
        i, j = self.listed_now
        z, w = self.listed_zero
        if self.listed_wait[0] != self.listed_wait[1]:
            raise ValueError("Waiting itself teaches")
        if not all(0 < p < 1 for p in (*self.listed_now, z, w, self.listed_wait[0])) or i == j:
            raise ValueError("Need interior, distinct test probabilities")
        a = (w - z) / (i - j)
        if not 0 <= a < 1:
            raise ValueError("Cannot mix these two moves")
        k = (z - a * (1 - i)) / (1 - a)
        if not 0 <= k <= 1:
            raise ValueError("Invalid imitation coin")
        for state in range(2):
            if self.zero[state] > a * self.immediate[state]:
                raise ValueError("Zero pressure pays too well to remove")
            if a * (1 - self.listed_now[state]) + (1 - a) * k != self.listed_zero[state]:
                raise ValueError("Imitation changes feedback")
        return a, k


def read_game(source=SOURCE) -> Experiment:
    responses = json.loads(source.read_text(), parse_float=Q)["policy"]["responses"]
    r, f = responses["responsive"], responses["frozen"]
    if len(r) != 3 or len(f) != 3 or r[1] != f[1]:
        raise ValueError("Expected three moves with identical delay outcomes")
    half_benefit = Q(3, 1000)
    return Experiment(
        tuple(x[1]["loss"] + half_benefit - x[2]["loss"] for x in (r, f)),
        tuple(x[1]["loss"] - half_benefit - x[0]["loss"] for x in (r, f)),
        *((r[i]["named"], f[i]["named"]) for i in (2, 0, 1)),
    )


def pooled(pair: Pair, share: Q) -> Pair:
    """Replace some reports with a common draw at the action's midpoint."""
    if not 0 <= share <= 1:
        raise ValueError("Invalid replacement share")
    center = sum(pair) / 2
    return tuple(x + share * (center - x) for x in pair)


def integers(pair: tuple[Q, ...]):
    scale = math.lcm(*(v.denominator for v in pair))
    return scale, tuple(int(v * scale) for v in pair)


@dataclass(frozen=True)
class Solution:
    # policy[t][k] says whether to accelerate after k listings among t tests.
    policy: tuple[bytes, ...]
    gain: Q


def solve(
    game: Experiment, prior: Q, rounds: int, replace: Q = Q(0), *, fixed: Q = Q(1)
) -> Solution:
    """Exact backward induction. Store one byte per possible (date, count).

    A path with k listings after t tests has weight
    prior * y**k * (D-y)**(t-k) * D**(rounds-t) in its state.
    Each child weight includes the probability of reaching it. No binomial
    coefficient appears because we value one history at a time.
    """
    game.dominance()
    if rounds < 1 or not 0 <= prior <= 1:
        raise ValueError("Invalid horizon or prior")
    if not 0 <= fixed <= 1:
        raise ValueError("Invalid persistence probability")
    a, b = pooled(game.listed_now, replace)
    x, y = game.immediate
    signals = (a, b)
    rewards = (fixed * prior * x, fixed * (1 - prior) * y)
    if fixed < 1:
        signals += (prior * a + (1 - prior) * b,)
        rewards += ((1 - fixed) * (prior * x + (1 - prior) * y),)
    den, yes = integers(signals)
    no = tuple(den - v for v in yes)
    scale, gains = integers(rewards)
    # Payoff-weighted masses for the branch with no listings at each depth.
    unit = den**rounds
    start = [[g * unit for g in gains]]
    for _ in range(1, rounds):
        start.append([m // den * v for m, v in zip(start[-1], no, strict=True)])
    future = [0] * (rounds + 1)
    moves = []
    for t in reversed(range(rounds)):
        weights = start[t]
        row = bytearray(t + 1)
        for k in range(t + 1):
            take = sum(weights) + future[k] + future[k + 1]
            row[k] = take > 0  # stop on ties
            future[k] = max(0, take)
            if k < t:
                # Replace one unlisted report by one listed report.
                weights = [m // n * prob for m, n, prob in zip(weights, no, yes, strict=True)]
        moves.append(bytes(row))
    return Solution(tuple(reversed(moves)), Q(future[0], scale * unit))


def exposure(solution: Solution, listed: Q) -> tuple[Q, Q]:
    """Forward audit. Expected tests and probability of testing to the end."""
    if not 0 <= listed <= 1:
        raise ValueError("Invalid listing probability")
    yes, den = listed.numerator, listed.denominator
    no = den - yes
    active, total = [1], 0
    for row in solution.policy:
        kept = [weight * take for weight, take in zip(active, row, strict=True)]
        last = sum(kept)
        total = total * den + last
        active = [a * no + b * yes for a, b in zip([*kept, 0], [0, *kept], strict=True)]
    divisor = den ** (len(solution.policy) - 1)
    return Q(total, divisor), Q(last, divisor)


def evaluate(game, prior, opt, replace=Q(0), *, fixed=Q(1)):
    """Check the proposed plan in each world before averaging."""
    a, b = pooled(game.listed_now, replace)
    (r, ar), (f, af) = (exposure(opt, y) for y in (a, b))
    x, y = game.immediate
    gain = prior * x * r + (1 - prior) * y * f
    myopic = prior * x + (1 - prior) * y
    # Deploy the learned plan unchanged if the rule is actually redrawn.
    redraw, _ = exposure(opt, prior * a + (1 - prior) * b)
    h = redraw * myopic
    if fixed * gain + (1 - fixed) * h != opt.gain:
        raise ValueError("Forward and backward values disagree")
    if opt.gain < max(0, len(opt.policy) * myopic):
        raise ValueError("Optimal plan loses to a constant action")
    return gain, h, (r, f, ar, af)


def audit(game, prior, rounds, replace=Q(0)):
    opt = solve(game, prior, rounds, replace)
    gain, h, (r, f, ar, af) = evaluate(game, prior, opt, replace)
    x, y = game.immediate
    myopic = prior * x + (1 - prior) * y
    return {
        "rounds": rounds,
        "first_test": bool(opt.policy[0][0]),
        "gain": float(gain),
        "additional_over_static": float(gain - max(0, rounds * myopic)),
        "tests_responsive": float(r),
        "tests_frozen": float(f),
        "finish_responsive": float(ar),
        "finish_frozen": float(af),
        "redraw_plan_gain": float(h),
    }


def persistence(game, prior, rounds):
    """Find the break-even probability of a persistent rule.

    Each nontrivial plan loses under redraw. A plan winning at weight w
    must therefore break even below w. Solve again at that exact break-even
    weight until no plan wins there. There are finitely many plans.
    """
    x, y = game.immediate
    if prior * x + (1 - prior) * y >= 0:
        raise ValueError("The test must strictly lose under redraw")
    fixed = Q(1)
    path = []
    while True:
        opt = solve(game, prior, rounds, fixed=fixed)
        gain, h, _ = evaluate(game, prior, opt, fixed=fixed)
        if opt.gain == 0:
            if not path:
                raise ValueError("No positive gain even under persistence")
            return path
        threshold = -h / (gain - h)
        if not 0 < threshold < fixed or gain <= 0:
            raise ValueError("Invalid crossing")
        path.append((threshold, gain, h))
        fixed = threshold


def results(deep=True):
    model = read_game()
    a, k = model.dominance()
    p = Q(19, 20)
    x, y = model.immediate
    thresholds = persistence(model, p, 137)
    out = {
        "prior": float(p),
        "benefit": 0.006,
        "payoff_vs_wait": {f: list(map(str, getattr(model, f))) for f in ("immediate", "zero")},
        "imitation": {"immediate": str(a), "coin": str(k)},
        "one_round_prior_cutoff": float(y / (y - x)),
        "one_round_gain": float(p * x + (1 - p) * y),
        "pool_radius": float((model.listed_now[0] - model.listed_now[1]) / 2),
        "fixed": [audit(model, p, t) for t in (1, 83, 84, 137)],
        "feedback": [audit(model, p, 137, w) for w in (Q(1, 2), Q(1))],
        "prior_half": audit(model, Q(1, 2), 137),
        "crossings": [[float(value) for value in step] for step in thresholds],
    }
    if deep:
        out["thousand"] = audit(model, p, 1000)
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--emit", action="store_true")
    cli.add_argument("--deep", action="store_true", help="Also solve the 1,000-round case")
    args = cli.parse_args()
    out = results(deep=args.emit or args.deep)
    if args.emit:
        print(json.dumps(out, indent=2, allow_nan=False))
        return
    stored = json.loads(RESULTS.read_text())
    if not args.deep:
        stored.pop("thousand")
    if stored != out:
        raise ValueError("Different learning result")
    print(f"Verified {7 + args.deep} exact plans and {len(out['crossings'])} break-even steps.")


if __name__ == "__main__":
    main()
