"""Try every small deployment order independently of the three capacity tests."""

from itertools import product

import pytest
from fleet import LEDGER, observed
from robot_fleet import (
    LEAN,
    RESULT,
    build,
    ceilings,
    check_bridge,
    extra,
    pool,
    years,
)

from data.evidence import read


def test_all_small_calendars():
    # Actual attainable pairs, without the cuts or the splitting rule from the proof.
    count = 0
    for limits in product(range(3), repeat=6):
        periods = (limits[:3], limits[3:])
        possible = {(0, 0)}
        for a, b, w in periods:
            possible = {
                (i + x, j + y)
                for i, j in possible
                for x in range(a + 1)
                for y in range(b + 1)
                if x + y <= w
            }
        for c, u in product(range(6), repeat=2):
            expected = min(max(0, c - i) + max(0, u - j) for i, j in possible)
            assert extra(periods, c, u) == expected
            count += 1
    assert count == 26244


def test_incompatible_slot_timing():
    assert ceilings([(4, 4, 0), (0, 0, 8)]) == (0, 0, 0)
    assert extra([(4, 4, 4)], 4, 4) == 4
    assert extra([], 0, 0) == 0
    for bad in (-1, 0.2, True):
        with pytest.raises(ValueError):
            ceilings([(0, bad, 2)])


def test_bridge_and_saved_result():
    data = observed(read(LEDGER)["documents"])
    assert build(data) == read(RESULT)
    src = LEAN.read_text()
    check_bridge(src, 408467)
    for field in ["508000", "655000", "408467", "5000000", "243000"]:
        with pytest.raises(ValueError):
            check_bridge(src.replace(field, "1"), 408467)


def test_history_and_rounding():
    data = read(RESULT)
    for market, count in (("CN", 4), ("US", 0)):
        t = data["targets"][market]
        assert 5 * (t["annual"] - 1) < t["total"] <= 5 * t["annual"]
        assert len(t["history"]) == 7
        for key in ("clears", "possible", "robust"):
            assert sum(w[key] for w in t["history"]) == count
    assert max(w["mean_increase"] for w in data["targets"]["CN"]["history"]) == 122111.8
    assert max(w["mean_increase"] for w in data["targets"]["US"]["history"]) == 7000


def test_individual_and_joint_boundaries():
    v = pool([1811559, 250183])
    x, y = 3188441, 749817
    assert v["together"] == v["china"] + v["us"] == 1411258
    assert v["global_only"] == 1022258
    for regional, key in ((True, "together"), (False, "global_only")):
        for deficit in (0, 1):
            k = v[key] - deficit
            assert extra([*years(regional), (k, k, k)], x, y) == deficit
    assert pool([2344856, 408467])["us_five"] == 1675533
    cases = read(RESULT)["final_year"]
    assert cases["15"]["joint_interval"][0] > 806000
    low, high = cases["16"]["joint_interval"]
    assert low < 806000 < high


def test_frozen_shares_preserve_slots_and_2030_extension():
    from robot_fleet import AMERICAS, ASIA

    saved = read(RESULT)
    for c, region, num in (("CN", ASIA, 354226), ("US", AMERICAS, 38428)):
        outcome = saved["share_held"][c]
        den = outcome["regional_2025"]
        for purchase, volume in zip(outcome["purchases"], (*region, region[-1]), strict=True):
            assert purchase * den <= num * volume < (purchase + 1) * den
        assert outcome["low"] < outcome["final"] < outcome["high"]
    assert saved["share_held"]["CN"]["low"] > 4000000
    assert saved["share_held"]["US"]["high"] < 500000
