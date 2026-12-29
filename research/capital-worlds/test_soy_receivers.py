"""Reverse screen, missing pairs and potential physical replacement."""

from itertools import combinations, permutations, product

import pytest
from soy_receivers import ORIGINS, YEARS, common, displacement, incompatible, match, retained
from soy_routes import BR, CN, US


def test_exposure_requires_both_years():
    panel = {(j, i, y): 1 for j in (1, 2) for i in ORIGINS for y in YEARS}
    missing = (2, BR, 2024)
    assert common(panel, {missing}, [US]) == {1, 2}
    assert common(panel, {missing}, ORIGINS) == {1}
    del panel[missing]
    assert common(panel, set(), ORIGINS) == {1}


def test_open_absences_and_two_directions():
    sent = {US: {8: 8, 9: -6, 10: 9, CN: -15}, BR: {8: -7, 9: 3, 10: -6, CN: 20}}
    observed = {US: {8: -1, 10: 5}, BR: {8: -10, 9: 7}}
    assert match(observed, sent, (US, BR)) == 5
    assert match(observed, sent, (BR, US)) == 3
    assert match({US: {}, BR: {}}, sent, (US, BR)) == 13
    assert match(sent, sent, (BR, US)) == 3


def test_declining_to_growing_route_min_and_max():
    for a, b, c, d in product(range(-2, 3), repeat=4):
        delta = {US: a, BR: b, 1: c, 2: d}
        if a < 0 or b > 0:
            assert retained(delta, US, BR) == (0, 0)
            continue
        new = [i for i, x in delta.items() for _ in range(x)] + [0] * (-sum(delta.values()))
        old = [i for i, x in delta.items() for _ in range(-x)] + [0] * sum(delta.values())
        assigned = [
            sum(i == BR and j == US for i, j in zip(old, p, strict=True))
            for p in set(permutations(new))
        ]
        assert retained(delta, US, BR) == (min(assigned), max(assigned))


def test_incompatible_pairs_cannot_offset_across_markets():
    assert incompatible([4000, 1000], [2000, 6000]) == [1, 2]
    with pytest.raises(ValueError):
        incompatible([4000], [])


def test_demand_padding_floor_even_if_other_origins_turn_over():
    count = 0
    for a, b, c, d, e, f in product(range(3), repeat=6):
        w, z = a + b + c, d + e + f
        floor, cap = displacement(a, b, w, d, e, z)
        # All sets of new US positions among prior buyers and any new absorption.
        feasible = [sum(i < b for i in x) for x in combinations(range(max(w, z)), d)]
        assert floor == min(feasible) and floor <= cap <= max(feasible)
        count += 1
    assert count == 729
    with pytest.raises(ValueError, match="pool"):
        displacement(1, 2, 2, 2, 0, 2)
