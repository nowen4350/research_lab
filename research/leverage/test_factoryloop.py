from itertools import product

import pytest

from data.evidence import read
from research.leverage.factoryloop import (
    HERE,
    calendar,
    deliveries,
    lean_check,
    match,
    projection,
    report,
    thousand,
    trials,
)


def reference():
    return read(HERE / "factoryloop.json")


def test_archive_values_and_changes():
    r = reference()
    assert report(r["inputs"]) == r
    c = r["change_units"]
    assert c["domestic"] == c["passenger"] + c["commercial"] == -1178000
    assert c["domestic"] + c["export"] == c["sold"] == 1681000
    assert c["produced"] != c["sold"]
    assert r["byd_change_units"] == {"all": -75883, "bev": 192218, "phev": -268101}


def test_fleet_paths():
    p = reference()["fleet"]
    assert p["last_year_net_nev"] == 12080000
    for case in p["scenarios"].values():
        assert 10 * (48970000 + case["required_net_nev"]) == 3 * case["end_autos"]
        assert case["share_if_repeat_pct"] < 30
        assert abs(case["mean_per_year"] * 9 - 2 * case["required_net_nev"]) <= 4


def test_mislabelled_vehicle_rows():
    x = reference()["inputs"]
    x["jan_nov_thousand"][1]["domestic"] += 6
    with pytest.raises(ValueError, match="totals"):
        report(x)
    y = reference()["inputs"]
    y["byd_world_passenger_units"]["bev"][0] += 1
    with pytest.raises(ValueError, match="mix"):
        report(y)


def test_units_and_conflicts():
    assert thousand("1128.8") == 11288
    assert thousand("3.71", 100000) == 371000
    with pytest.raises(ValueError, match="Fractional"):
        thousand("0.02")
    with pytest.raises(ValueError, match="conflicting"):
        match("10万 11万", r"(\d+)万")
    with pytest.raises(ValueError, match="Missing"):
        deliveries("11月,新能源汽车产销分别完成2万辆和1万辆")


def test_not_every_denominator_is_admissible():
    x = reference()["inputs"]
    with pytest.raises(ValueError):
        projection(list(reversed(x["june_thousand"])), 30)
    x["jan_nov_thousand"].reverse()
    with pytest.raises(ValueError, match="denominator"):
        report(x)


def test_same_supply_count_different_dates():
    r = trials()
    lean_check(r)
    assert [r[name]["lines"][-1] for name in ("timely", "one_late", "early", "last")] == [
        64,
        32,
        64,
        2,
    ]
    assert r["one_late"]["binding_dates"] == [1]
    assert calendar([])["lines"] == [1]
    r["one_late"]["deliveries"][0] = 1
    with pytest.raises(ValueError):
        lean_check(r)


def test_invalid_kits():
    for bad in (-1, 1.5, True):
        with pytest.raises(ValueError):
            calendar([bad])


def test_all_small_dispatches():
    """Independent search includes idling and keeping unspent kit inventory."""
    count = 0
    for shipments in product(range(4), repeat=6):
        states = {(1, 0)}
        for delivery in shipments:
            states = {
                (n + started, stock + delivery - started)
                for n, stock in states
                for started in range(1 + min(n, stock + delivery))
            }
        assert max(n for n, _ in states) == calendar(shipments)["lines"][-1]
        count += 1
    assert count == 4096
