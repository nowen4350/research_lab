"""Check both the stock constraint and the country counterfactual."""

import json
from itertools import product

import pytest
from magnet_window import WINDOW, calculate, compare


def test_extra_stock_is_minimal_for_all_two_month_binary_flows():
    # Simulate actual balances, keeping the old net domestic inflow fixed.
    for x in product((0, 1), repeat=12):
        a = {"china": x[:2], "other": x[2:4], "exports": x[4:6]}
        b = {"china": x[6:8], "other": x[8:10], "exports": x[10:]}
        balance = [x[4 + m] - x[m] - x[2 + m] for m in range(2)]
        for stock in range(7):
            on_hand = stock
            for i in range(2):
                on_hand += balance[i] + x[6 + i] + x[8 + i] - x[10 + i]
                if on_hand < 0:
                    break
            else:
                break
        assert compare(a, b, b["china"])["peak"] == stock


def test_later_arrivals_and_baseline_choice():
    saved = json.loads(WINDOW.read_text())
    assert calculate(saved["monthly_kg"]) == saved
    trials = saved["changes"]["2024_2026"]
    frozen = trials["repeat_china"]
    assert frozen["gap_kg"][-1] == -18019
    assert (frozen["peak"], frozen["month"]) == (592929, 5)
    assert trials["reported"]["peak"] == 139261
    assert trials["zero_china"]["peak"] == 2913202
    assert saved["changes"]["2025_2026"]["repeat_china"]["gap_kg"][-1] == 239942
    for group in saved["changes"].values():
        d, e, f = (group[k]["peak"] for k in ("reported", "repeat_china", "zero_china"))
        assert d <= e <= f


def test_missing_or_changed_quantities_fail():
    rows = json.loads(WINDOW.read_text())["monthly_kg"]
    rows["2025"]["exports"][0] += 1
    with pytest.raises(ValueError, match="October anchor"):
        calculate(rows)
    with pytest.raises(ValueError):
        compare(rows["2024"], rows["2026"], [0] * 9)
