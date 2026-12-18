"""Compare the grouped planner with independent assignments to named papers."""

from collections import Counter
from fractions import Fraction as F
from functools import cache
from itertools import product
from math import factorial

import pytest
import review
import transfer_review as policy


def raw_lists(shape):
    """Invent unique IDs and rebuild each pattern without using the planner."""
    rows, grades = {}, {}
    for i, (a, b, s) in enumerate(shape):
        rows[i] = dict(
            year=2000,
            topic=i,
            orders={
                "summary": list(range(a + s)),
                "question": list(range(a, a + s + b)),
            },
        )
        grades[2000, i] = {}
    return list(rows.values()), grades


def direct(rows, grades):
    def success(row, name):
        return any(grades[2000, row["topic"]].get(p) == 2 for p in row["orders"][name])

    total = 0
    for row in rows:
        total += success(row, "question") - success(row, "summary")
    return total


def test_all_local_patterns_and_every_one_step_private_binding():
    cases = set(policy.CASES) | {(0, 0, 3), (2, 1, 1), (2, 1, 0), (0, 0, 0)}
    for shape in cases:
        rows, grades = raw_lists([shape])
        n = sum(shape)
        for answers in product((-1, 0, 2), repeat=n):
            grades[2000, 0] = dict(enumerate(answers))
            net, raw, active = policy.groups(rows, grades)
            blocks = policy.canonical(raw)
            assert net == direct(rows, grades)
            for question, keys in active.items():
                for y, t, p in keys:
                    assert answers[p] == -1
                    for hit in (0, 2):
                        updated = {(y, t): grades[y, t] | {p: hit}}
                        after, remaining, _ = policy.groups(rows, updated)
                        change, following = policy.reply(blocks, question, hit == 2)
                        assert (after, policy.canonical(remaining)) == (net + change, following)
            if -1 not in answers:
                assert not blocks


def brute(shape, initial, d):
    """Try every named review, deriving influential pairs from full truth tables."""
    rows, _ = raw_lists(shape)
    keys = [(i, p) for i, g in enumerate(shape) for p in range(sum(g))]
    results = {}
    for bits in product((0, 1), repeat=len(keys)):
        grades = {(2000, i): {} for i in range(len(rows))}
        for (i, p), hit in zip(keys, bits, strict=True):
            grades[2000, i][p] = 2 * hit
        results[bits] = initial + direct(rows, grades)

    @cache
    def solve(state):
        matches = {
            bits: v
            for bits, v in results.items()
            if all(s == -1 or s == b for s, b in zip(state, bits, strict=True))
        }
        if min(matches.values()) > 0 or max(matches.values()) <= 0:
            return 0, 0, 0
        choices = []
        for i, g in enumerate(state):
            if g != -1 or not any(
                matches[(*k[:i], 1 - k[i], *k[i + 1 :])] != v for k, v in matches.items()
            ):
                continue
            no, yes = (solve((*state[:i], value, *state[i + 1 :])) for value in (0, 1))
            choices.append(
                (
                    1 + F((d - 1) * no[0] + yes[0], d),
                    1 + F((d - 1) * no[1] + yes[1], d),
                    1 + max(no[2], yes[2]),
                )
            )
        return (
            min(c[0] for c in choices),
            F(sum(c[1] for c in choices), len(choices)),
            min(c[2] for c in choices),
        )

    return solve((-1,) * len(keys))


@pytest.mark.parametrize("d", policy.DENOMINATORS)
def test_distinct_and_repeated_groups_against_brute_force(d):
    for cases, lead in [
        ([(1, 1, 2), (1, 0, 1)], 1),
        ([(1, 0, 1)] * 2 + [(0, 2, 0)], 0),
        ([(2, 1, 0), (1, 0, 0)], 1),
    ]:
        n = policy.size(cases)
        groups = policy.canonical(cases)
        solve = policy.Planner(d)
        opt, rand, depth, _ = solve(lead, groups)
        assert (F(opt, d**n), F(rand, d**n * factorial(n)), depth) == brute(cases, lead, d)
        stopped = policy.paths(lambda hits, k, solve=solve: solve, lead, groups)
        assert policy.costs(stopped, n, d)["mean"] == str(F(opt, d**n))
        solve.table.cache_clear()


def test_original_nine_judgments_and_reduced_queue():
    first = policy.canonical([(1, 0, 0)] * 5 + [(0, 1, 1), (1, 0, 1)])
    results = policy.report(3, first)
    for d, model in zip(policy.DENOMINATORS, review.MODELS[:2], strict=True):
        rate = f"1/{d}"
        row = results["orders"][rate]
        prior = review.planner(model)
        expected = review.summary(prior(review.EMPTY), review.N)
        assert row["replayed"][rate]["mean"] == expected["expected_adaptive"]
        assert F(row["random_among_active"]) < F(expected["expected_random"])
        assert row["minimum_worst_case"] == expected["minimax"]
        prior.cache_clear()
    assert policy.report(2, first[:1])["done"] is True
    with pytest.raises(ValueError):
        policy.Planner(0)
    assert policy.size(policy.CASES) == 27
    assert policy.bounds(policy.NET, policy.canonical(policy.CASES)) == (-6, 9)


def test_updating_order_against_complete_named_assignments():
    cases = [(1, 0, 0)] * 5 + [(0, 1, 1), (1, 0, 1)]
    rows, initial = raw_lists(cases)
    blocks = policy.canonical(cases)
    policy.check_lists(rows, initial, 0, blocks)
    with pytest.raises(ValueError, match="original lists"):
        policy.check_lists(rows, initial, 1, blocks)
    plans = {d: policy.Planner(d) for d in (2, 10)}
    # In the last two cases the shared paper comes first in the invented lists.
    keys = [(i, 0) for i in range(5)] + [(5, 1), (5, 0), (6, 0), (6, 1)]
    tally = Counter()
    for bits in product((0, 1), repeat=9):
        truth = dict(zip(keys, bits, strict=True))
        grades = {key: {} for key in initial}
        positives = attempts = 0
        while True:
            net, raw, active = policy.groups(rows, grades)
            # Compare likelihoods directly without the simplified odds formula.
            rate = (
                2
                if F(1, 2) ** attempts > F(1, 10) ** positives * F(9, 10) ** (attempts - positives)
                else 10
            )
            question = plans[rate](net + 3, policy.canonical(raw))[3]
            if question is None:
                assert (net + 3 > 0) == (review.difference(bits) > 0)
                break
            year, topic, p = min(active[question])
            grade = truth[topic, p]
            grades[year, topic][p] = 2 * grade
            positives += grade
            attempts += 1
        for name in review.MODELS:
            tally[name] += review.weight(sum(bits), name) * attempts
    cost = policy.report(3, blocks)["orders"]["update"]["replayed"]
    for model, key, mass in zip(
        review.MODELS, ["1/2", "1/10", "shared_uniform"], [2**9, 10**9, factorial(10)], strict=True
    ):
        assert F(tally[model], mass) == F(cost[key]["mean"])
    for p in plans.values():
        p.table.cache_clear()
