from fractions import Fraction as F
from itertools import product

import pytest
from magnet_choice import plan
from product_graph import Edge, records, slots, walk
from robot_demand import cohorts, feasible, ledger, metrics, needed, wafers
from trade_baskets import CODES, validate


def test_replacements_are_built_once():
    assert list(cohorts(8, "linear", 2, 4)) == [(2, 2, 0), (4, 2, 0), (6, 4, 2), (8, 4, 2)]
    assert list(cohorts(8, "backloaded", 2, 4)) == [(0, 0, 0), (2, 2, 0), (4, 2, 0), (8, 6, 2)]
    with pytest.raises(ValueError):
        list(cohorts(1, "linear", 0))


def test_exhaustive_mass_and_prefix_checks():
    cases = 0
    for n, path, life, y, r, s in product(
        [0, 1, 3, 40], ["linear", "backloaded"], [1, 3, 8], [1, F(2, 3)], [0, F(1, 2), 1], [0, 1]
    ):
        rows = list(
            ledger(n, path, life, F(3, 2), yield_rate=y, return_rate=r, scrap_rate=s, horizon=6)
        )
        cap = max(needed(rows))
        assert feasible(rows, cap)
        assert not feasible(rows, cap - F(1, 1000000))
        assert sum(x.outside for x in rows) == (
            rows[-1].bank + rows[-1].installed + sum(x.loss for x in rows)
        )
        assert sum(x.builds - x.retires for x in rows) == n
        assert cap <= max(x.outside for x in rows)
        assert sum(x.outside for x in rows) >= n * F(3, 2)
        cases += 1
    assert cases == 288


def test_end_of_year_returns_do_not_pay_for_same_year():
    r = list(ledger(3, "linear", 1, 1, yield_rate=1, return_rate=1, horizon=3))
    assert [x.outside for x in r] == [1, 2, 2]
    assert [x.bank for x in r] == [0, 1, 2]
    assert [x.loss for x in r] == [0, 0, 0]
    full = list(ledger(10, "linear", 8, 1, yield_rate=F(1, 2), scrap_rate=1, horizon=2))
    assert [(x.outside, x.bank) for x in full] == [(10, 5), (5, 5)]


def test_lean_application_and_rates():
    rows = list(ledger(10**9, "linear", 8, 2))
    assert rows[-1].installed == 2_000_000_000
    assert len(rows) == 14 and rows[-1].year == 2040
    assert not feasible(rows, 140_000_000)
    assert metrics(rows)["retired"] == 428571428
    with pytest.raises(ValueError):
        list(ledger(10, "linear", 2, 2, yield_rate=0))
    with pytest.raises(TypeError):
        list(ledger(10, "linear", 2, 2.5))


def test_pressure_and_wafer_units():
    linear = metrics(list(ledger(10**9, "linear", 8, F(5, 2))))
    later = metrics(list(ledger(10**9, "backloaded", 8, F(5, 2))))
    assert later["peak_units"] > linear["peak_units"]
    assert later["built"] < linear["built"]
    assert wafers(3, 1, 1, diameter=2, packing=1, yield_rate=1) == 1
    assert wafers(4, 1, 1, diameter=2, packing=1, yield_rate=1) == 2
    with pytest.raises(ValueError, match="Die too large"):
        wafers(1, 1, 100, diameter=2)


@pytest.mark.parametrize("cost", [1, 3])
def test_order_of_observations(cost):
    for known, name in [(False, "fleet"), (True, "kg")]:
        first = plan(known, 1, cost)
        second = plan(known, 2, cost)
        assert first["first"] == name
        assert second["gain"] >= first["gain"] > 0


def test_graph_alternatives_are_unquantified():
    edges, _ = records()
    steps = list(walk(edges, "design:RoArm-M2-S", 4))
    options = [e for _, e in steps if e.kind == "one_of"]
    assert len(options) == 2 and all(e.count is None for e in options)
    assert any(e.end == "company:Espressif" for _, e in steps)
    assert not any("Defense" in e.end for _, e in steps)
    cyclic = [Edge("a", "test", "b", "x"), Edge("b", "test", "a", "x")]
    assert len(list(walk(cyclic, "a", 8))) == 2
    assert list(walk(cyclic, "a", 1, True))[0][1].start == "b"


def test_configuration_rejects_cycles_and_double_counts():
    x = {
        "motors": {"m": {"type": "X"}},
        "motorgroups": {"x": ["m"]},
        "controllers": {"a": {"attached_motors": ["x"]}},
    }
    assert slots(x) == {"x": {"X": 1}}
    for parts in (["m", "m"], ["x"], []):
        x["motorgroups"]["x"] = parts
        with pytest.raises(ValueError):
            slots(x)


def test_market_checks_require_all_30_reconciliations():
    rows = [
        dict(year=y, code=c, difference=0, cn=1, total=2) for y in range(2020, 2025) for c in CODES
    ]
    validate(rows)
    with pytest.raises(ValueError):
        validate(rows[:-1])
    rows[0]["difference"] = 1
    with pytest.raises(ValueError):
        validate(rows)


def test_delayed_expansion_and_mixed_lives():
    from robot_demand import expansion

    rows = list(ledger(4, "linear", 8, 1, yield_rate=1, horizon=4))
    assert expansion(rows, 0, 0) == 1
    assert expansion(rows, 0, 1) is None
    assert expansion(rows, 1, 4) == 0
    later = list(ledger(4, "backloaded", 8, 1, yield_rate=1, horizon=4))
    assert expansion(later, 0, 1) == F(4, 3)
    seq = list(cohorts(8, "linear", (1, 3), 4))
    assert seq[:3] == [(2, 2, 0), (4, 3, 1), (6, F(7, 2), F(3, 2))]
    assert sum(a - r for _, a, r in seq) == 8
