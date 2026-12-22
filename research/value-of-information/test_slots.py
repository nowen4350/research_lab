import itertools
from fractions import Fraction as F

import score_slots
import slots


def test_short_optimum_by_enumerating_paths_and_adaptive_policy_trees():
    # Two periods. For each first observation enumerate both initial choices
    # and all 16 second-period maps from type to action.
    for cases in slots.CASES.values():
        for capacity in range(5):
            table, expected = slots.plan(cases, (slots.NORMAL, slots.SURGE), capacity)
            exhaustive = 0
            for i, count in enumerate(slots.NORMAL):
                costs = []
                for first, *rest in itertools.product([False, True], repeat=5):
                    used = first * cases[i][-1]
                    if any(
                        used + a * case[-1] > capacity for a, case in zip(rest, cases, strict=True)
                    ):
                        continue

                    def cost(k, take, cases=cases):
                        skip, residual, fee, _ = cases[k]
                        return residual + fee if take else skip

                    costs.append(
                        sum(
                            n * (cost(i, first) + cost(j, rest[j]))
                            for j, n in enumerate(slots.SURGE)
                        )
                    )
                exhaustive += count * min(costs)
            assert expected == F(exhaustive, 100)
            actual = sum(
                a * b * score_slots.replay((i, j), capacity, cases, table)
                for i, a in enumerate(slots.NORMAL)
                for j, b in enumerate(slots.SURGE)
            )
            assert actual == exhaustive


def test_full_capacity_and_ties():
    for cases in slots.CASES.values():
        table, _ = slots.plan(cases, slots.model(True), 16)
        assert table[0][16] == [False, True, True, True]
        assert table[0][0] == [False] * 4


def test_score_replay():
    import json

    assert score_slots.score() == json.loads((slots.HERE / "slots-results.json").read_text())
