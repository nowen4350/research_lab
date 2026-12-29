"""Adversarial and archive-independent checks of the magnet accounting."""

import json
from itertools import product

import pytest
from magnet_balance import RESULT, gross_net, match, mode_check, unpaired


def test_switch_can_create_a_gross_gain_with_no_net_replacement():
    assert gross_net({"a": 4, "b": 1}, {"a": 1, "b": 2, "c": 2}) == {
        "added": 3,
        "lost": 3,
        "net": 0,
    }


def test_carry_only_counts_the_last_months():
    assert [unpaired(10, [1, 1], [8, 3], k) for k in range(3)] == [8, 5, 0]
    with pytest.raises(ValueError):
        unpaired(1, [], [5], 2)
    with pytest.raises(ValueError):
        unpaired(-1, [1], [5], 0)


def test_timing_against_all_small_integer_assignments():
    # One lot per month, starting one month before receipts. A lot can wait or go unused.
    for bits in product(range(2), repeat=7):
        sent, received = bits[:4], bits[4:]
        for lag in range(4):
            choices = [
                [None] + [i for i, n in enumerate(sent) if n and 0 <= j - i <= lag] if v else [None]
                for j, v in enumerate(received, 1)
            ]
            best = 0
            for allocation in product(*choices):
                used = [i for i in allocation if i is not None]
                if len(used) == len(set(used)):
                    best = max(best, len(used))
            answer = match([0] * 11 + list(sent) + [0] * 7, list(received) + [0] * 7, lag)
            assert answer["missing_kg"] == sum(received) - best


def test_cannot_match_with_a_future_month_or_spend_a_tonne_twice():
    with pytest.raises(ValueError):
        match([0] * 21, [0] * 10, 3)
    sent = [0] * 13 + [8] + [0] * 8
    assert match(sent, [4, 5, 7] + [0] * 7, 3)["missing_kg"] == 8
    assert match(sent, [4] + [0] * 9, 3)["missing_kg"] == 4


def test_shipping_screen_needs_both_value_coverage_and_positive_weight():
    row = dict(GEN_VAL=40, GEN_QY2=100, AIR_VAL=15, VES_VAL=25, AIR_WGT=10, VES_WGT=70)
    assert mode_check(row) == 20
    assert mode_check(dict(row, GEN_VAL=41)) == 0
    assert mode_check(dict(row, AIR_WGT=0, VES_WGT=0)) == 0
    assert mode_check(dict(row, VES_WGT=100)) == 0


def test_replacement_threshold_and_origin_decomposition():
    result = json.loads(RESULT.read_text())
    rows = result["months"]
    for scope in ("nd", "sm", "metal"):
        for row in rows.values():
            s = row[scope]
            assert 0 <= s["japan_kg"] <= s["other_kg"]
            assert s["other_kg"] + s["china_kg"] == s["consumption_kg"]
    for period, part in result["other_nd_kg"].items():
        a, b = (rows[k]["nd"] for k in period.split("_"))
        assert part["added"] - part["lost"] == part["net"] == b["other_kg"] - a["other_kg"]
    a, b = (rows[k]["nd"] for k in ("202410", "202610"))
    assert b["consumption_kg"] - a["consumption_kg"] == 306571
    assert a["consumption_kg"] - (b["consumption_kg"] - b["japan_kg"]) == 203671
    assert result["other_nd_kg"]["202412_202512"] == {"added": 343455, "lost": 347116, "net": -3661}


def test_reporters_and_monthly_timing_are_separate():
    result = json.loads(RESULT.read_text())
    m = result["months"]
    windows = ("202412", "202512")
    assert sum(m[k]["jp"]["to_us"] - m[k]["metal"]["japan_general_kg"] for k in windows) == 4592
    assert result["early_2024_kg"] == 72797
    assert result["unpaired_kg"]["nd"]["3"] == 121574
    nd = result["timing"]["nd"]
    assert nd["visible"]["3"]["missing_kg"] == 132181
    assert nd["all_masked"]["2"]["missing_kg"] == 36461
    assert nd["all_masked"]["3"]["missing_kg"] == 0
    assert nd["observed_kg"] == 504195 and nd["revisions_kg"] == 0
    assert result["timing"]["metal"]["all_masked"]["3"]["missing_kg"] == 125180
    for kind, line in result["timing"].items():
        assert line["observed_kg"] + line["revisions_kg"] == m["202610"][kind]["japan_general_kg"]
        for lag in ("0", "1", "2", "3", "6", "12"):
            loose = line["all_masked"][lag]["missing_kg"]
            strict = line["visible"][lag]["missing_kg"]
            assert 0 <= loose <= strict <= line["observed_kg"]
            assert (
                strict + line["revisions_kg"] >= result["unpaired_kg"][kind][lag]
                or line["revisions_kg"] < 0
            )
