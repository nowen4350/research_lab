"""Independent allocation and negative controls for Crown's repeated applications."""

import json
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_options import AMOUNT, deficit, supplier_set


def assign_units(stock, choices):
    """Enumeration of every assignment of indivisible kg, including none."""
    best = 0
    for plan in product(*[(None, *route) for route in choices]):
        if all(plan.count(i) <= q for i, q in stock.items()):
            best = max(best, len(plan) - plan.count(None))
    return len(choices) - best


def test_cut_equals_all_small_assignments():
    n = 0
    for left, right in product(range(3), repeat=2):
        stock = {"left": left, "right": right}
        for wishes in product(({"left"}, {"right"}, {"left", "right"}), repeat=4):
            assert deficit(stock, [(1, group) for group in wishes]) == assign_units(stock, wishes)
            n += 1
    assert n == 729


def test_can_have_enough_total_and_still_need_another_source():
    assert deficit({1: 7, 2: 1}, [(5, {1, 2}), (2, {2})]) == 1
    assert deficit({1: 7, 2: 1}, [(5, {1}), (2, {1, 2})]) == 0
    with pytest.raises(ValueError):
        deficit({1: 2}, [(1, {3})])
    with pytest.raises(ValueError):
        deficit({1: 1}, [(1, set())])


def test_repeated_export_routes_do_not_double_available_mass():
    direct = {"OriginCountry": "A", "ExportCountry": "A", "ExclusionQty": "10"}
    via = {**direct, "ExportCountry": "B"}
    assert supplier_set({AMOUNT: "10"}, [direct, via]) == {"A"}
    with pytest.raises(ValueError):
        supplier_set({AMOUNT: "20"}, [direct, via])


def test_same_applicant_and_code_opposite_mill_positions():
    r = json.loads(PUBLIC.read_bytes())["fire_kg"]["crown"]["other_applications"]
    assert r["objections_narrow"] == r["narrow"] == 32 and r["objections_wide"] == 0
    assert r["narrow_at_95_days"] == 26 and r["wide_at_95_days"] == 20
    assert r["repeated_narrow"] == {
        "annual_each": 3500000,
        "average_each": 1500000,
        "lead_days": 160,
        "coverage_pct": [0, 100],
    }
    assert r["previous_approval_different_text"] == 17


def test_counterexample_to_adding_wide_applications():
    r = json.loads(PUBLIC.read_bytes())["fire_kg"]["crown"]["other_applications"]["wide_routes"]
    assert r["annual_2025_origin_pool"] == 780294749 < r["if_sum_route_rows"]
    assert r["route_rows"] == 43
    tests = r["scenarios"]
    assert [
        tests[k]["gap_2025"] for k in ("filed", "same_limits", "common_point", "unrestricted")
    ] == [239638674, 112560836, 0, 0]
    assert tests["same_limits"]["range"][0] == 75270288
    assert tests["filed"]["need"] == 702500000
    assert tests["one_per_scale"]["need"] == 136500000
    assert tests["one_per_scale"]["years_with_enough"] == 17
    assert r["if_all_28_months"]["filed_gap"] == 109727303
    assert r["if_fully_pooled_uniform_2025"]["opening"] == 7359187
