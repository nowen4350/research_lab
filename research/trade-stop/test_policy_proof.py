"""Check exact numbers and deliberately break the assumptions of policy-proof.md."""

import json
from fractions import Fraction as F
from itertools import product

import policy_proof as m
import pytest


def test_results():
    assert m.RESULT.read_text() == m.render()


def test_protected_orders_detect_changed_output_and_missing_comparisons():
    sample = json.loads((m.HERE / "order-agents.json").read_text())
    assert m.orders(sample) == {"cases": 12, "windows": 23, "different_requests": 23}
    sample["2024"]["late"]["book"]["due_first"][0]["vehicle_millidays"] += 1
    with pytest.raises(ValueError, match="Physical mismatch"):
        m.orders(sample)
    del sample["2024"]["late"]
    with pytest.raises(ValueError, match="Incomplete"):
        m.orders(sample)


def test_maximin_with_and_without_interior_optimum():
    assert m.solve(((F(1), F(0)), (F(0), F(1)))) == (F(1, 2), F(1, 2))
    assert m.solve(((F(2), F(4)), (F(1), F(3)))) == (2, 1)
    assert m.solve(((F(0), F(1)), (F(3), F(2)))) == (2, 0)


def test_two_round_exhaustive_adaptive_rules():
    # Each of four failed pairs can trigger a different second-round decision.
    # The first allocator action is hidden, the past pair is public.
    choices = (F(0), F(2, 5), F(1, 2), F(1))

    def worst(p, next_p):
        total = []
        for left in (0, 1):
            value = 0
            for buy, weight in enumerate((p, 1 - p)):
                now = (F(3, 4) if buy == 0 else F(1, 2)) if buy == left else F(0)
                x = next_p[2 * buy + left]
                later = min(F(3, 4) * x, F(1, 2) * (1 - x))
                value += weight * (now + (1 - now) * later)
            total.append(value)
        return min(total)

    rules = [worst(p, tail) for p, *tail in product(choices, repeat=5)]
    assert len(rules) == 1024
    assert max(rules) == m.retry(2)[0] == F(51, 100)


def test_curves_and_adaptive_upper_bound():
    for n, k in product(range(1, 33), (F(1), F(9, 10), F(1, 4))):
        v = m.compare(n, k)
        assert v["mix"] == F(2, 5)
        assert v["best"] == 1 - (1 - k * F(3, 10)) ** n
        assert v["fair"] == 1 - (1 - k * F(1, 4)) ** n
        for p in (0, 1):
            assert m.retry(n, k, F(p))[0] == 0


def test_ninety_five_compares_guarantees():
    target = F(19, 20)
    assert all((m.compare(n)["ratio"] >= target) == (n >= 8) for n in range(1, 33))
    assert m.compare(8)["fair"] < F(9, 10)
    assert m.compare(8, F(9, 10))["ratio"] < target <= m.compare(9, F(9, 10))["ratio"]


def test_persistent_closure_is_a_different_experiment():
    outage = m.compare(8, F(9, 10), persistent=True)
    assert outage["ratio"] == m.compare(8)["ratio"]
    assert outage["best"] < m.compare(8, F(9, 10))["best"]
    assert outage["fair"] < m.compare(8, F(9, 10))["fair"]
    assert outage["ratio"] > m.compare(8, F(9, 10))["ratio"]


def test_information_leak():
    x = m.exercise()
    assert len(x["plans"]) == 5
    assert x["plans"]["wait/stop"] == x["best"] == F(78, 5)
    assert x["plans"]["wait/wait"] == F(63, 5)
    assert x["preview"] == 17 > x["best"]


def test_envelope_is_sharp_in_the_limit():
    for k in (10, 100, 1000, 10**30):
        p = F(1, k)
        step = m.one_step(p, 50 + 22 / p, F(50), F(5, 6))
        assert step["reciprocal_factor"] <= 1
        assert step["hold"] == (1 - p) * F(125, 3)
        assert step["stop_ratio"] >= F(24, 25)
    assert step["stop_ratio"] < F(24, 25) + F(1, 10**29)


def test_mean_alone_fails():
    x = m.one_step(F(1, 2), F(130), F(10, 3), F(9, 10))
    assert x["reciprocal_factor"] == F(108, 13) > 1
    assert x["hold"] == F(87, 2)
    assert x["stop_ratio"] == F(80, 87) < F(19, 20)
    with pytest.raises(ValueError, match="mean"):
        m.one_step(F(1, 2), F(130), F(4), F(9, 10))


def test_reciprocal_condition_in_multiplier_units():
    # With discounted mean equal to spot, the condition has no probability term.
    for u, d, discount in product(
        (F(4, 3), F(2), F(4)), (F(1, 3), F(2, 3), F(1)), (F(5, 6), F(9, 10), F(1))
    ):
        q = (1 / discount - d) / (u - d)
        x = m.one_step(q, 60 * u, 60 * d, discount)
        assert (x["reciprocal_factor"] <= 1) == (discount * (u + d) <= 1 + u * d)
        if discount == 1 and d < 1:
            assert x["reciprocal_factor"] > 1
