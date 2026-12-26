"""Small counterexamples and independent checks of the timing and ownership examples."""

from fractions import Fraction as Q
from itertools import product

import bargain as b
import pytest
from replay_advantage import read


def test_menu_and_cheapest_offer():
    assert b.menu((0, 1, -3), (0, 0, 5)) == {
        "opportunity": 1,
        "fees": [1, 0, 4],
        "net": [-1, 0, 1],
        "best": [2],
    }
    assert b.menu((0, 1, -3), (0, 0, 5), 2)["best"] == [1]
    assert b.menu((0, 1, -3), (0, 0, 5), 0)["best"] == [2]
    assert b.menu((0, 0), (0, 0))["best"] == [0, 1]
    with pytest.raises(ValueError):
        b.menu((0,), (), -1)


def test_internal_premium_only_cancels_with_unchanged_behavior():
    before, after, lost = [b.choices(4, 4, i) for i in range(3)]
    assert before["best"] == ["bridge", "shield"]
    assert before["net"] == [-4, 4, 4]
    assert after["best"] == ["shield"] and after["benefit"][1] == 0
    assert before["pressure"] == after["pressure"] == [False, True, False]
    assert lost["income"][1] == -12 and lost["pressure"] == [False] * 3


def test_thresholds_all_rational_grids():
    for t in range(1, 17):
        for h in range(t + 1):
            tied = b.choices(h, t)
            assert tied["net"][1] == tied["net"][2]
            assert ("idle" not in tied["best"]) == (5 * h > 3 * t)
            for x in range(3 * t // 2 + 1):
                output = b.choices(h, t, 1, x)
                assert (output["best"] == ["shield"]) == (3 * t < 5 * h + x and x < h)
                assert output["fees"][2] == max(3 * t - x, 4 * h + x)


def test_cheaper_with_higher_reservation():
    initial, improved = (b.choices(4, 4, 1, i) for i in (0, 5))
    assert initial["cost"] == [0, 12, 12]
    assert improved["cost"] == [0, 2, 7]
    assert initial["fees"][2] == 16 and improved["fees"][2] == 21
    assert initial["best"] == ["shield"] and improved["best"] == ["bridge"]
    assert b.choices(4, 4, 1, 4)["best"] == ["bridge", "shield"]
    with pytest.raises(ValueError):
        b.choices(4, 4, 1, 7)


def test_front_loading_and_stop_at_first_failure():
    m = b.Market(5, 11, 3, 1, 2, 11)
    assert m.first() == 4 and m.first(1) == 5 and m.first(4) is None
    assert b.discounted(m, 0, [True] * 5) == 3
    assert b.discounted(m, 0, [False, *([True] * 4)]) == -8
    assert b.discounted(m, 0, [False] * 5) == 0
    for fund in range(6):
        payoff = max(b.discounted(m, fund, p) for p in product([True, False], repeat=5))
        assert (payoff == 0) == (fund >= 4)


def test_break_even_and_no_loss():
    for row in [(0, 0, 7, 0, 2, 3), (5, 0, 0, 0, 1, 4), (5, 0, 7, 0, 3, 0), (5, 0, 7, 0, 3, 3)]:
        m = b.Market(*row)
        assert m.minimum() == 0 and m.first() is None
    assert b.Market(5, 0, 7, 0, 3, 4).minimum() == 7
    assert b.Market(5, 0, 7, 0, 3, 3).continuous() == 7
    with pytest.raises(ValueError):
        b.Market(1, 0, 1, 0, 0, 1)


def test_grid_and_commitment_cost():
    for h in range(301):
        row = b.campaign(h, 300)
        assert row["survive"]["annual"] == (h == 0 or 60 < h <= 200 or h > 240)
        assert row["survive"]["divisible"] == (h > 240)
        costs = [Q(v) for v in row["support"].values()]
        assert costs == sorted(costs)
    at_six = b.campaign(6, 10)
    assert at_six["survive"] == {
        "annual": True,
        "quarterly": False,
        "monthly": False,
        "divisible": False,
    }
    at_seven = b.campaign(7, 10)
    assert at_seven["annual_line"] and not any(at_seven["survive"].values())
    assert at_seven["support"] == b.campaign(0, 10, commercial=11)["support"]
    assert at_seven["support"] == b.campaign(10, 10)["support"]


def test_finer_time_converges_only_with_a_resolution_bound():
    # Two and three periods do not nest. Half a year can be dearer than one third.
    m = b.Market(1, 0, 9, 0, 5, 3)
    assert m.schedule(2) > m.schedule(3)
    for n in range(1, 55):
        assert 0 <= m.continuous() - m.schedule(n) <= Q(m.burn, n)
    with pytest.raises(ValueError):
        m.schedule(0)


def test_capital_thresholds_and_income():
    for x in range(100):
        v = b.line_case(x)
        assert v["a_relative_gain"] == (x < 40)
        assert v["a_relative_loss"] == (x > 40)
        assert v["starts"] == (x < 4) and v["backing"] == (x >= 3)
        assert v["buyer"] == (-1 if x < 4 else 4)
        assert v["margin_income"][0] < 300 and v["margin_income"][1] > 150
    assert b.shift() == read("bargain")["shift"]


def test_same_software_reweights_only_with_different_physical_limits():
    for x, y, s, t in product(range(1, 8), repeat=4):
        if t <= s:
            continue
        earlier = min(x, s) * min(y, t)
        later = min(x, t) * min(y, s)
        assert (later > earlier) == (s < x and y < t and y < x)


def test_direct_enumeration():
    assert b.verify() == {"menus": 675, "schedules": 50490, "markets": 3456, "paths": 295488}


def test_deterrence_and_growing_share_can_coexist():
    report = b.resolution()
    assert report["decisions"] == 161 * 91
    assert report["examples"]["67"] == [64, 99]
    assert report["examples"]["102"] == [99, 99]
    assert report["examples"]["103"] == []
    with pytest.raises(ValueError):
        b.coexist(0, 11, 4, 0, 7, 5, 1)


def test_other_share_and_demand_combinations():
    for a, before, c in product(range(1, 6), repeat=3):
        for cap, demand, tolerance in product(range(7), repeat=3):
            interval = b.coexist(a, before, c, 1, cap, demand, tolerance)
            expected = [
                y
                for y in range(1, cap + 1)
                if max(0, demand - y) <= tolerance and Q(c, c + y) > Q(a, a + before)
            ]
            if not expected:
                assert interval == []
            else:
                assert list(range(interval[0], interval[1] + 1)) == expected
