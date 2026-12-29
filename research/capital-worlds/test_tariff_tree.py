"""Independent full-history deviation checks for the compressed public game."""

import json
from fractions import Fraction as Q
from itertools import product

import pytest
import tariff_tree as t


def unmerged(rounds, likelihood, unit):
    """Keep both covered actions and both news outcomes, even at identical odds."""
    count = 0

    def visit(history):
        nonlocal count
        if len(history) == rounds:
            return t.END, ((Q(0), Q(0)),) * 2
        count += 1
        # Rebuild each belief directly from the ordered observations.
        pos = neg = Q(1, 2)
        for _, good in history:
            pos *= Q(likelihood if good else 1, likelihood + 1)
            neg *= Q(1 if good else likelihood, likelihood + 1)
        p = pos / (pos + neg)
        news = p * Q(likelihood, likelihood + 1) + (1 - p) * Q(1, likelihood + 1)
        after = {(i, b): visit(history + [(i, b)]) for i, b in product(range(2), repeat=2)}
        for b in range(2):
            assert after[0, b][0] == after[1, b][0]
        k = sum(1 if good else -1 for _, good in history)
        proposal = t.step(k, after[0, 1][0], after[0, 0][0], likelihood=likelihood, scale=unit)
        x, y = Q(proposal.target, unit), Q(proposal.cover, unit)

        def evaluate(role, mode):
            # mode 0 follows the proposal. mode 1 best responds at every history.
            def payoff(i, j):
                if i != j:
                    if role == 0:
                        return 1 + p if i == 0 else 2 - p
                    return -(1 + 2 * p) if i == 0 else -(3 - 2 * p)
                return (
                    news * after[i, 1][1][role][mode] + (1 - news) * after[i, 0][1][role][mode]
                ) / 2

            if role == 0:
                a, b = (y * payoff(i, 0) + (1 - y) * payoff(i, 1) for i in range(2))
                own = x
            else:
                a, b = (x * payoff(0, j) + (1 - x) * payoff(1, j) for j in range(2))
                own = y
            return max(a, b) if mode else own * a + (1 - own) * b

        exact = tuple(tuple(evaluate(role, m) for m in range(2)) for role in range(2))
        for (lo, hi), (follow, dev) in zip((proposal.sender, proposal.buyer), exact, strict=True):
            assert Q(lo, unit) <= follow <= dev <= Q(hi, unit)
        return proposal, exact

    root, _ = visit([])
    return root, count


@pytest.mark.parametrize("depth,r,unit", [(3, 1, 100), (4, 2, 100), (5, 3, t.UNIT), (6, 2, t.UNIT)])
def test_history_dependent_best_responses(depth, r, unit):
    root, n = unmerged(depth, r, unit)
    merged = t.solve(depth, likelihood=r, scale=unit)
    assert n == (4**depth - 1) // 3
    assert merged["root"] == root._asdict()
    assert merged["states"] == depth * (depth + 1) // 2


def test_terminal_information_and_leak():
    # Two positive signals have posterior 4/5 from a prior of 1/2.
    v = t.step(2, t.END, t.END)
    x, y = Q(v.target, t.UNIT), Q(v.cover, t.UNIT)
    assert (x, y) == (Q(7, 20), Q(3, 5))
    assert (1 - y) * Q(9, 5) == y * Q(6, 5) == Q(18, 25)
    losses = [[0, Q(13, 5)], [Q(7, 5), 0]]
    # Minimize before seeing the target, or after it has leaked.
    committed = min(x * losses[0][j] + (1 - x) * losses[1][j] for j in range(2))
    after = x * min(losses[0]) + (1 - x) * min(losses[1])
    assert committed == Q(91, 100) and after == 0
    assert v.buyer[0] == v.buyer[1] == -committed * t.UNIT


def test_uninformative_closed_form():
    for n in range(1, 16):
        root = t.solve(n, likelihood=1)["root"]
        # Equal mixing. With probability 1/2, match and discount by 1/2.
        for name, v in (("sender", Q(1)), ("buyer", Q(-4, 3))):
            exact = v * (1 - Q(1, 4) ** n)
            low, high = root[name]
            assert Q(low, t.UNIT) <= exact <= Q(high, t.UNIT)


def test_delay_interval_and_worst_errors():
    # At the best b for robustness, both outside options bind equally.
    for a, d, f in product(range(-2, 3), repeat=3):
        for b in range(-10, 11):
            best = 2 * d <= b + 2 * a and b + 2 * d <= 2 * f
            assert best == (2 * (d - a) <= b <= 2 * (f - d))
        for e in (0, 1):
            b = f - a
            corners = product((-e, e), repeat=3)
            at_all = all(Q(b, 2) - (d + j) >= max(-(a + i), b - (f + k)) for i, j, k in corners)
            assert at_all == (2 * d + 4 * e <= a + f)


def test_saved_tables_and_refusals():
    saved = json.loads(t.RESULTS.read_text())
    t.validate(saved)
    assert saved["three"] == json.loads(json.dumps(t.solve(3)))
    assert saved["long"]["max_gain_units"] == 4
    saved["long"]["states"] -= 1
    with pytest.raises(ValueError):
        t.validate(saved)
    with pytest.raises(ValueError):
        t.solve(0)
    with pytest.raises(ValueError):
        t.fraction(0, 1, 10)
