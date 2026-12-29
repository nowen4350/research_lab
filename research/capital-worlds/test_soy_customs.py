"""Do national units and matched dispatch windows preserve the same comparison?"""

from datetime import date
from itertools import product

import pytest
from soy_customs import clock_cap, horizon
from soy_routes import CN
from soy_shipping import CHINA, Load


def test_calendar_limits_churn_across_blocks():
    # Two potential contemporaneous exchanges, cancelled on opposite dates.
    u = [{CN: -10, 11: 10, 12: -9}, {CN: -10, 11: -8, 12: 10}]
    b = [{CN: 10, 11: -10}, {CN: 10, 12: -10}]
    assert clock_cap(u, b) == 3
    # A large annual exchange can have zero overlap within every block.
    assert clock_cap([{CN: -10, 11: 10}, {CN: 0}], [{CN: 0}, {CN: 10, 11: -10}]) == 0
    with pytest.raises(ValueError):
        clock_cap(u, b[:1])


def test_all_compatible_unit_assignments():
    for a, b, c, d, e, f in product(range(2), repeat=6):
        u = [{CN: -a, 11: c, 12: d}, {CN: -b, 11: e, 12: f}]
        v = [{CN: 1, 11: -1, 12: -1} for _ in range(2)]
        expected = int(a and (c or d)) + int(b and (e or f))
        assert clock_cap(u, v) == expected


def test_smallest_delay_and_insufficient_supply():
    def row(m, kg):
        x = date(2024, m, 1)
        return Load(x, x, CHINA, kg)

    x, y, z = row(1, 3), row(2, 2), row(3, 4)
    assert horizon([x, y], [z]) == 60
    assert horizon([z], [z]) == 0
    assert horizon([x], [z]) is None
