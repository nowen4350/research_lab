"""Cross-check exact probabilities by enumerating short outcome strings and error budgets."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb, prod

import pytest
from motion import ONE, THREE, TWO
from signs import observe, rates, verdicts


def test_every_conditional_tail_has_the_stated_size():
    for null in [F(1, 2), F(4, 5)]:
        for d in range(129):
            mass = Counter()
            for i, answer in enumerate(verdicts(d, null)):
                mass[answer] += comb(d, i) * null**i * (1 - null) ** (d - i)
            assert sum(mass.values()) == 1
            assert max(mass["positive"], mass["negative"]) <= F(1, 40)
    assert verdicts(5, F(1, 2)) == ["open"] * 6
    assert verdicts(6, F(1, 2)) == ["negative"] + ["open"] * 5 + ["positive"]


def test_full_string_enumeration_matches_trinomial():
    for a, b, null in [(F(3, 8), F(3, 32), F(1, 2)), (F(1, 8), F(1, 32), F(4, 5))]:
        expected = {"negative": F(0), "positive": F(0), "open": F(0)}
        chance = [a, b, 1 - a - b]
        for sample in product(range(3), repeat=7):
            n = sample.count(0) + sample.count(1)
            k = sample.count(0)
            binomial = [comb(n, i) * null**i * (1 - null) ** (n - i) for i in range(n + 1)]
            if sum(binomial[: k + 1]) <= F(1, 40):
                result = "negative"
            elif sum(binomial[k:]) <= F(1, 40):
                result = "positive"
            else:
                result = "open"
            expected[result] += prod(chance[i] for i in sample)
        assert rates(7, a, b, null=null) == expected


def test_equal_current_can_hide_very_different_detection_probabilities():
    # Three has no C-to-B changes. Six B-to-C changes suffice for a positive verdict.
    exact = sum(comb(32, i) * F(3, 32) ** i * F(29, 32) ** (32 - i) for i in range(6, 33))
    assert observe(THREE, 32)["positive"] == exact
    assert observe(TWO, 32)["positive"] > 7 * exact
    assert observe(ONE, 128)["positive"] == observe(ONE, 128)["negative"]


def test_logging_the_measurement_rule_matters():
    naive = observe(ONE, 128, retain_c=F(1, 4))
    corrected = observe(ONE, 128, retain_c=F(1, 4), correct=True)
    assert naive["positive"] > F(7, 10)
    assert corrected["open"] >= F(19, 20)
    with pytest.raises(ValueError, match="retention"):
        observe(ONE, 128, retain_c=0)
    with pytest.raises(ValueError, match="budget"):
        rates(0, F(1, 4), F(1, 4))
