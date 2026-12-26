import json
from fractions import Fraction as F
from itertools import product

import pytest
from redirect import HERE, calendar, rows, verify
from reserve_game import award, saddle


def test_reject_bad_certificates():
    x = [1] + [0] * 149
    row = ([], [0], 1, 0, 0)
    assert verify([row], 0, x, [1])[:3] == (1, 1, 0)
    with pytest.raises(ValueError, match="dual weights"):
        verify([row, row], 0, x, [1, 1])
    with pytest.raises(ValueError, match="primal plan"):
        verify([row], 0, [0] * 150, [1])
    with pytest.raises(ValueError, match="duality gap"):
        verify([row], 0, x, [0])
    with pytest.raises(ValueError, match="integer"):
        verify([row], 0, x, [0.9])


def test_calendar_controls():
    data = calendar()

    def shortfalls(upto):
        total = 0
        for cls in data:
            worst = net = 0
            for month, (world, china) in enumerate(cls[:upto]):
                net += china - ((world - china) // 4 if month >= 2 else 0)
                worst = max(net, worst)
            total += worst
        return total

    assert shortfalls(10) == 488535
    for report in json.loads((HERE / "redirect.json").read_bytes()):
        assert report["floor"] == shortfalls(report["lag"] + 2)
        assert report["stock"]["0"] == shortfalls(10)
        k = report["pace"]
        assert report["stock"][str(k - 1)] == report["floor"] + 1


def test_lag_and_shared_slot_conservation():
    matrix = list(rows(calendar(), 1))
    # March slots released by any class appear only in April.
    assert ([3, 52], [2], 43793, 251188, 0) in matrix
    assert any(103 in receive and 4 in receive for _, receive, *_ in matrix)
    assert not any(103 in receive and 3 in receive for _, receive, *_ in matrix)
    assert ([102, 112, 122, 132, 142], [52, 62, 72, 82, 92], 0, 0, 0) in matrix
    assert ([52, 62, 72, 82, 92], [], 0, 0, 1) in matrix


def test_award_matches_all_small_splits():
    for asks in product(range(3), repeat=3):
        offers = list(zip(asks, [1, 2, 3], strict=True))
        for q in range(7):
            feasible = [
                sum(a * b for a, b in zip(asks, x, strict=True))
                for x in product(range(2), range(3), range(4))
                if sum(x) == q
            ]
            assert award(offers, q) == min(feasible)
    with pytest.raises(ValueError):
        award([(1, 2)], 3)


def test_exact_saddles():
    records = json.loads((HERE / "reserve_game.json").read_bytes())
    for case in records.values():
        p, q = ([F(v) for v in case[k]] for k in ("buyer", "stress"))
        assert saddle(case["regret"], p, q) == F(case["value"])
    with pytest.raises(ValueError, match="gap"):
        saddle([[1, 0], [0, 1]], [1, 0], [0, 1])
