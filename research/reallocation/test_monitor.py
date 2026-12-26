from itertools import product

import pytest
from monitor import allocation, check, paths


def test_design():
    check()
    with pytest.raises(ValueError, match="Cycle"):
        list(paths({"X": ["Y"], "Y": ["X"]}, "X"))


def test_bounds_match_enumeration():
    for g, u, m, o, c, e in product(range(4), repeat=6):
        feasible = [
            i for i in range(g + 1) if i + o <= u and c <= i and i + e <= g and 700 * i <= 1000 * m
        ]
        if feasible:
            assert allocation(g, u, m, 700, other=o, confirmed=c, excluded=e) == (
                min(feasible),
                max(feasible),
            )
        else:
            with pytest.raises(ValueError):
                allocation(g, u, m, 700, other=o, confirmed=c, excluded=e)


def test_interior_game():
    from fractions import Fraction

    # A purely hypothetical interior case, holding detection fixed.
    benefit, cost, detection, avoided = 1, 2, Fraction(1, 2), 8
    probability = cost / (detection * avoided)
    for sanction, expected in ((4, Fraction(1, 2)), (8, Fraction(1, 4))):
        audit = benefit / (detection * sanction)
        assert 0 < audit == expected < 1 and 0 < probability < 1
        assert benefit - audit * detection * sanction == 0
        assert probability * detection * avoided - cost == 0
