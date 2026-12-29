"""Independent origin and destination caps on direct swaps."""

from itertools import product

from soy_buyers import screen, tighten
from soy_routes import AR, BR, CN, US, swaps


def test_potential_ignores_non_growers_and_uses_threshold():
    d = {US: {CN: -4, 1: 3, 2: 8}, BR: {CN: 1, 1: -3, 2: -1}, AR: {CN: -1, 1: -4, 2: -9}}
    assert screen(d, 3) == {1: 3}
    assert swaps(d) == 1


def test_direction_and_unobserved_markets():
    d = {US: {CN: -12, 1: 4, 2: 4}, BR: {CN: 10, 1: -4, 2: -4}}
    for x, y in product(range(-5, 6), repeat=2):
        check = {1: {US: x, BR: y}}
        keep = min(4, max(0, x), max(0, -y))
        assert swaps(tighten(d, check)) == 4 + keep
        assert swaps(tighten(d, check, only=True)) == keep
        assert swaps(tighten(d, {**check, CN: {US: -3, BR: 5}})) == 3
        assert swaps(tighten(d, {**check, CN: {US: -3, BR: -1}})) == 0
