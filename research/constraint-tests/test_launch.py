from itertools import combinations_with_replacement, product

import pytest
from ct_sources import HERE, read
from launch import verify


def test_shared_endpoint_and_recall():
    r = read(HERE / "launch.json")
    verify(r)
    r["shanghai"]["recall"]["domestic"] += 35836
    with pytest.raises(ValueError):
        verify(r)
    r = read(HERE / "launch.json")
    r["series"]["2018Q3"] += 1
    with pytest.raises(ValueError):
        verify(r)


def test_overlap_and_switching():
    pairs = list(combinations_with_replacement(range(4), 2))
    plans = []
    for (a, b), (x, y) in product(pairs, repeat=2):
        old, quick, cheap, both = min(a, x), min(b, x), min(a, y), min(b, y)
        assert old + both - quick - cheap == max(0, both - max(a, x))
        plans.append((old, quick, cheap, both))
    negative = 0
    for first, second in product(plans, repeat=2):
        old, quick, cheap, both = map(max, first, second)
        if old + both < quick + cheap:
            negative += 1
            assert all(q[1:3] != (quick, cheap) for q in (first, second))
    assert len(plans) == 100 and negative > 0


def test_same_baseline_all_feasible_gains():
    for made, saving in product(range(12), repeat=2):
        gains = set()
        for slots in range(made + saving + 2):
            limit = min(slots, made + saving)
            if min(made, limit) == made:
                gains.add(limit - made)
        assert gains == set(range(saving + 1))
