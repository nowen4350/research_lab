"""Independent dated dispatch and material stress checks."""

from fractions import Fraction as Q
from itertools import product

import copper as cu
import pytest


def forward(gap, plant, accessible, lag, rate, days):
    left, stock, misses = accessible, plant * 365, 0
    for t in range(days):
        load = min(rate, left) if t >= lag else 0
        left -= load
        stock += 365 * load
        served = min(stock, gap)
        stock -= served
        misses += gap - served
    return misses


def test_daily_dispatch_agrees_with_closed_form():
    for case in product(
        (0, 1, 364, 365, 366, 1551), range(4), range(4), range(7), range(4), range(7)
    ):
        assert cu.missed(*case) == forward(*case)


def test_release_thresholds_are_sharp():
    g, plant = cu.REPORTED - cu.REFINERY, cu.PLANTS
    assert not cu.missed(g, plant, 332817, 18, 2055)
    assert cu.missed(g, plant, 332816, 18, 2055)
    assert cu.missed(g, plant, 332817, 18, 2054)
    assert cu.missed(g, plant, cu.COMEX, 19, 1000000)
    for share, lag, rate, scaled, _ in cu.us()["scenarios"]:
        assert forward(g, plant, cu.COMEX * share // 100, lag, rate, 180) == scaled


def test_feed_bridge_cannot_use_same_scrap_twice():
    for need, local, pool in product(range(6), repeat=3):
        for elsewhere in range(pool + 1):
            minimum = min(
                max(0, need - a - b) for a in range(local + 1) for b in range(pool - elsewhere + 1)
            )
            assert cu.outside(need, local, pool, elsewhere) == minimum
    limits = cu.china()["estimates"]
    assert limits["usgs"]["outside_if_all_secondary_here"] < 7000000
    assert limits["usgs"]["outside_if_aurubis_maps"] > 7000000
    assert 2 * limits["industry"]["outside_if_aurubis_maps"] < 13410000


def test_geometric_paths_and_substitution():
    for growth, per_machine, life, recover, needed in cu.scaling()["paths"]:
        mass = Q(800000)
        for _ in range(life):
            mass /= Q(growth) * Q(per_machine)
        assert float(max(0, 800000 - Q(recover) * mass)) == pytest.approx(needed, abs=0.00051)
    assert cu.cohort(10, Q(1, 2), 2) == 0
    assert cu.cohort(10, 1, 3, Q(4, 5)) == 2
    assert cu.cohort(10, 3, 2, 0) == 10


def test_invalid_flows():
    with pytest.raises(ValueError):
        cu.cohort(4, 1, 3, 1.01)
    with pytest.raises(ValueError):
        cu.missed(3, 1, -1, 0, 0)
    with pytest.raises(ValueError):
        cu.outside(2, 1, 1, 2)
