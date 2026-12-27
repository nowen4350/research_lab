"""Check source coverage, denominators, strict break-even and incidence."""

from fractions import Fraction

import pytest
from bottleneck_data import food_rows
from food180 import RESULTS, basket, producer_cases, results, waste_test
from scarcity import food_cost

from data.evidence import read


def test_replay_and_counterfactuals():
    saved = read(RESULTS)
    assert results(saved["inputs"]) == saved
    for channel, pay, rate in [("counter", 34.3, 30), ("home", 16, 14.8)]:
        row = saved["meals"][channel]
        assert row["combined"] == food_cost(pay, 5, 3, rate, 0.5, 50)
        assert row["combined"]["net"] - row["waste_only"]["net"] == pytest.approx(0.05 * pay)
        assert row["no_hours_released"]["net"] == pytest.approx(row["waste_only"]["net"] - 0.5)
        threshold = saved["waste"][channel]["pay_pct_for_one_cent_net_at_mean_value"]
        assert food_cost(pay, threshold, 3, rate, 0.5, 0)["net"] == 1
        for passed in (0, 50, 100):
            case = food_cost(pay, 5, 3, rate, 0.5, passed)
            assert case["net"] == row["combined"]["net"]
            assert case["price_cut"] == pytest.approx(case["net"] * passed / 100)


def test_same_mass_can_reverse_decision():
    for rate in (14.8, 30, 50):
        case = waste_test(16, rate)
        # Weigh the remaining lots directly after taking the whole reduction from one.
        cheap_left = (0.5 - rate / 100) + 5 * 0.5
        dear_left = 0.5 + 5 * (0.5 - rate / 100)
        assert case["low_value_net"] == pytest.approx(3 - cheap_left - 0.5)
        assert case["high_value_net"] == pytest.approx(3 - dear_left - 0.5)
        assert case["low_value_net"] <= 0 < case["high_value_net"]
    with pytest.raises(ValueError):
        waste_test(16, 51)


def test_only_schedulable_hours_reduce_payroll():
    for pay, rate, expected in [(34.3, 30, 19.24), (16, 14.8, 72.60)]:
        row = waste_test(pay, rate)
        covered = row["coverage_pct_at_10pct_productivity_gain"]
        assert round(covered, 2) == expected
        for share, sign in [(covered - 0.1, -1), (covered + 0.1, 1)]:
            eligible = pay * share / 100
            after = pay - eligible + eligible / 1.1
            assert sign * (pay - after + 3 * rate / 100 - 0.5 - 1) > 0


def test_contract_break_even_needs_one_more_day_than_a_tie():
    for rate in [*range(1, 51), 14.8]:
        benefit = 3 * Fraction(str(rate)) / 100
        live = int(Fraction(1, 2) * 180 // benefit) + 1
        expected = live if live <= 180 else None
        assert waste_test(16, rate)["min_live_days_waste_only_at_mean_value"] == expected
    assert waste_test(34.3, 30)["min_live_days_waste_only_at_mean_value"] == 101


def test_weights_are_dollars_and_scoped_wages():
    amounts = read(RESULTS)["inputs"]["ers_2025_million_usd"]
    fresh = basket(amounts)
    # Rebuild the changes in millions before dividing by household spending.
    delta = 0.05 * 13045.3 + (0.03 * 0.148 - 0.005) * (27258.4 + 43137.4)
    assert fresh["fresh_combined_home_cents"] == round(100 * delta / 921796.5, 5)
    assert fresh["national_processing_5_cents"] == round(5 * 165693.6 / 2083297.5, 4)
    assert fresh["national_both_5_cents"] == round(5 * (31433.8 + 165693.6) / 2083297.5, 4)
    with pytest.raises(ValueError):
        basket({**amounts, "fresh_retail_pay": 71000})


def test_gross_output_weights_and_coverage():
    rows = read(RESULTS)["inputs"]["bea_2017_pay_inputs_output_million_usd"]
    observed = producer_cases(rows)
    assert observed["farms"]["pay_cut_5_cents"] == round(5 * 30861 / 405644, 4)
    assert observed["processing"]["input_cut_1_cents"] == round(548885 / 719894, 4)
    assert [observed[k]["input_cut_wins"] for k in ("farms", "processing")] == [5, 14]
    for key, payroll, inputs in [("1111B0", 0.23, 0.71), ("111300", 0.86, 0.39)]:
        p, m, y = rows[key]
        assert (round(5 * p / y, 2), round(m / y, 2)) == (payroll, inputs)
    rows["311111"] = rows.pop("311410")
    with pytest.raises(ValueError):
        producer_cases(rows)


def test_accounts_do_not_mix_units_or_repeat_cells():
    row = {
        "Year": "2025",
        "Type": "Food",
        "Unit": "Cents per domestic food dollar",
        "AccountName": "Food at home",
        "Series": "Industry group by primary factor",
        "CategoryName": "Food retail",
        "ValueTypeDesc": "Salary and benefits",
        "Value": "16",
    }
    assert not food_rows([row | {"Unit": "Million U.S. dollars"}, row | {"Year": 2024}])
    with pytest.raises(ValueError):
        food_rows([row, row])
