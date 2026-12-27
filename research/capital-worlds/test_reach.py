import json
from fractions import Fraction as F
from itertools import product

import pytest
from reach import HERE, collect, compare, outlook, steel_case


def test_coverage():
    record = collect()
    assert record == json.loads((HERE / "reach-lock.json").read_text())
    assert record["steel"]["threshold"] == "58209/4288709"
    assert record["vehicles"]["threshold"] == "2629653/55175228"
    assert 1 < record["steel_corner_pct"][0] < record["steel_corner_pct"][1] < 2
    assert record["auto_panel_loss_cn"] == 631362


def test_unequal_implementations():
    # Enumerate observed and rounded boundaries, including a tie.
    for a, b, x, y in product([-1, 0, 1], repeat=4):
        us, cn, pu, pc = [F(n, 20) for n in (1590 + a, 20102 + b, 1436 + x, 204 + y)]
        early, full, w = steel_case(us, cn, pu, pc)
        assert F(compare(early, full)["threshold"]) == w
        for q in (0, F(1, 100), w, F(2, 100), 1):
            diff = us * 100 * (pu + q * (100 - pu)) - cn * 50 * (pc + q * (100 - pc))
            assert (diff == 0) == (q == w)
            assert (diff < 0) == (q > w)
    with pytest.raises(ValueError):
        compare([10, 3], [30, 4])


def test_same_window():
    assert outlook({"2025-10": [8, 9], "2026-10": [5, 3]})["rival"] == [2, 0]
    frozen = collect()["outlook"]
    assert frozen["primary"] == [2570081, 1693530]
    assert frozen["rival"] == [2722763, 1062168]
