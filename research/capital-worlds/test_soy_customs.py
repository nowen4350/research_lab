"""Do national units and matched dispatch windows preserve the same comparison?"""

from datetime import date
from itertools import product

import pytest
from soy_customs import churn, clock_cap, horizon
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


def test_turnover_tipping_point_and_different_buyers():
    us, br = {CN: 1000, 1: 3000}, {CN: 0, 1: 4000}
    later = {CN: 0, 1: 3000}, {CN: 1000, 1: 3000}
    out = churn(us, later[0], br, later[1])
    assert out["China_cap"] == 1 and out["full_at_ppm"] == 333334
    assert out["US_net_recovery_ppm"] is None and out["Brazil_net_cut_ppm"] == 333334
    net = churn(us, later[0] | {2: 500}, br, later[1])
    assert net["US_net_recovery_ppm"] == 166667
    assert churn(us, {2: 9000}, br, later[1])["full_at_ppm"] is None
    assert churn(us, {1: 4000}, br, later[1])["full_at_ppm"] == 0
    assert churn(us, us, br, later[1])["full_at_ppm"] is None


def test_turnover_relaxes_only_common_tonnes():
    for a, b, c, d in product(range(4), repeat=4):
        # Volumes in multiples of 20 t keep all five permitted fractions integral.
        u, v, w, x = (k * 20000 for k in (a, b, c, d))
        out = churn({CN: 40000, 1: u}, {1: v}, {1: w}, {CN: 40000, 1: x})
        for p, count in out["by_percent"].items():
            permitted = [
                n
                for n in range(41)
                if v >= n * 1000
                and w >= n * 1000
                and min(u, v - n * 1000) * 100 >= min(u, v) * (100 - int(p))
                and min(x, w - n * 1000) * 100 >= min(x, w) * (100 - int(p))
            ]
            assert count == max(permitted)


def test_smallest_delay_and_insufficient_supply():
    def row(m, kg):
        x = date(2024, m, 1)
        return Load(x, x, CHINA, kg)

    x, y, z = row(1, 3), row(2, 2), row(3, 4)
    assert horizon([x, y], [z]) == 60
    assert horizon([z], [z]) == 0
    assert horizon([x], [z]) is None
