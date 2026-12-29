"""A small independent rationing calculation plus checks on the archived comparisons."""

import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import pytest


def test_saved_cases_cover_both_rules_and_horizons():
    rows = json.loads((Path(__file__).parent / "order-agents.json").read_text())
    assert set(rows) == {"2022", "2023", "2024"}
    runs = 0
    for year in rows.values():
        for name, case in year.items():
            if name in {"buyers", "inputs"}:
                continue
            n = 1 if name == "one_window" else 2
            assert len(case["fixed"]) == n
            for rule in ("flex", "book"):
                assert set(case[rule]) == {"car", "others", "all", "due_first", "automatic"}
                for path in case[rule].values():
                    assert len(path) == n
                    assert all(
                        0 <= t["vehicle_millidays"] <= 180000
                        and 0 <= t["household_electronics_millidays"] <= 180000
                        and 0 <= t["investment_electronics_millidays"] <= 180000
                        for t in path
                    )
            for due, ref in zip(case["book"]["due_first"], case["fixed"], strict=True):
                for key in (
                    "vehicle_millidays",
                    "investment_electronics_millidays",
                    "household_electronics_millidays",
                    "filled_change_bp",
                ):
                    assert due[key] == ref[key]
            runs += 11
    assert runs == 132


@pytest.fixture
def model():
    pytest.importorskip("numpy")
    import order_agents

    return order_agents


def pair(m, total=10):
    """Two car buyers. Each uses one Chinese and one Japanese input. Only Japan can replace."""
    from figaro import DEMAND, Network

    np = m.np
    n = len(m.GOODS)
    z = np.zeros((3, n, 3, n))
    final = np.zeros((3, n, 3, 4))
    for buyer in (1, 2):
        z[0, m.ELECTRONICS, buyer, m.CARS] = 1
        z[2, m.ELECTRONICS, buyer, m.CARS] = 1
        final[buyer, m.CARS, buyer, 1] = 2
    final[2, m.ELECTRONICS, 1, DEMAND.index("P3_S14")] = total
    net = Network(["CN", "US", "JP"], m.GOODS, z, final, np.zeros((3, n, 3)), np.zeros((6, 3, n)))
    ratings = np.zeros((n, n))
    ratings[m.ELECTRONICS, m.CARS] = 1
    terms = m.Case(transit=0, replace=1, qualification=0, divert=0.10)
    return m.Production(net, ratings, [0] * n, [0] * n, terms), net


def test_only_last_observed_fills_change_bids(model):
    m = model
    p, n = pair(m)
    actual = m.run(p, n, "car", periods=4)
    assert list(actual.advances) == [0, 1, 1, 0]
    assert list(actual.requested) == [2, 3, 3, 2]
    assert list(actual.factory[:, m.CARS]) == pytest.approx([0.75, 5 / 6, 5 / 6, 0.75])
    assert list(actual.household[:, m.ELECTRONICS]) == pytest.approx([0.90] * 4)
    for group in ("fixed", "all"):
        h = m.run(p, n, group, periods=4)
        assert list(h.factory[:, m.CARS]) == pytest.approx([0.75] * 4)


def test_cannot_sell_next_order_twice(model):
    m = model
    p, n = pair(m, 40)
    early = m.run(p, n, "all", periods=4, always=True)
    assert list(early.filled) == pytest.approx([4, 2, 2, 0])
    assert list(early.requested) == pytest.approx([4, 2, 2, 0])
    assert sum(early.filled) == sum(m.run(p, n, "fixed", periods=4).filled)
    fixed = m.run(p, n, "all", periods=4, always=True, contract=True)
    assert list(fixed.filled) == pytest.approx([2] * 4)


def test_signal_cutoff_is_strict_and_no_last_period_advance(model):
    m = model
    p, n = pair(m, 19)
    assert sum(m.run(p, n, "all", periods=3).advances) == 0
    assert sum(m.run(p, n, "all", periods=3, trigger=1).advances) == 2
    assert sum(m.run(p, n, "all", periods=1, always=True).advances) == 0
    with pytest.raises(ValueError):
        m.run(p, n, "car", trigger=1.2)


def test_every_split_against_exact_pair_arithmetic(model):
    m = model
    p, _ = pair(m)
    out = m.np.zeros_like(p.final)
    count = 0
    # Quantities are in halves. Check both sides and the household residual.
    for a, b, c, d, free, protect in product(
        range(3), range(3), range(2), range(2), range(9), (False, True)
    ):
        due = m.np.array([[0, a / 2, b / 2]])
        early = m.np.array([[0, c, d]])
        out[m.ELECTRONICS, 2] = free / 2
        sent, used = m.clear(p, out, due, early, protect)

        def split(x, y, cap):
            return [F(0), F(0)] if not x + y else [F(i * min(cap, x + y), x + y) for i in (x, y)]

        if protect:
            now = split(a, b, free)
            later = split(2 * c, 2 * d, max(0, free - a - b))
            target = [i + j for i, j in zip(now, later, strict=True)]
        else:
            target = split(a + 2 * c, b + 2 * d, free)
        assert list(sent[0]) == pytest.approx([0, *[float(i / 2) for i in target]])
        assert (out - used).sum() == pytest.approx(float((free - sum(target)) / 2))
        count += 1
    assert count == 648


def test_a_short_advance_can_send_a_false_alarm(model):
    m = model
    p, n = pair(m, 25)
    # Two normal claims fit. Each asks for a second unit on the first date.
    seed = m.run(p, n, "all", periods=4, always=True)
    assert seed.filled[0] == pytest.approx(2.5)
    # A supply interruption must first trigger the run. Make a fresh scarce pair
    # with one buyer reacting and winning its current claim in full.
    p, n = pair(m, 16)
    full = m.run(p, n, "car", periods=4)
    current = m.run(p, n, "car", periods=4, current_only=True)
    assert list(full.advances) == [0, 1, 1, 0]
    assert list(current.advances) == [0, 1, 0, 0]
