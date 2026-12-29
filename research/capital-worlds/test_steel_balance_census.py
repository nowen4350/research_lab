"""Synthetic identities, disallow unexplained gaps, and lock all real comparison counts."""

import json
from fractions import Fraction as F
from itertools import pairwise, product

import pytest
import steel_balance as study
import steel_balance_census as census
import steel_balance_containers as cans
import steel_balance_flows as flows
import steel_balance_revisions as revisions

RESULT = json.loads(study.PUBLIC.read_bytes())


def test_codes_units_and_effective_dates():
    c = census.cell_code
    assert c("7210500000 name (kg)", census.TIN_M, 202106, False) == "7210500000"
    assert c("7210500000 name (kg)", census.TIN_X, 202107, True) == "7210500000"
    assert c("7310210075 name (no)", census.CAN_M, 202507, False) == "7310210075"
    for name, codes, t in [
        ("7210500000 (kg)", census.TIN_M, 202107),
        ("7210500020 (kg)", census.TIN_M, 202106),
        ("7210500090 (no)", census.TIN_M, 202107),
        ("7310210075 (no)", census.CAN_M, 202506),
        ("7310210050 (no)", census.CAN_M, 202507),
        ("7310210070 (kg)", census.CAN_M, 202508),
        ("7310290000 (no)", census.CAN_M, 202508),
    ]:
        with pytest.raises(ValueError):
            c(name, codes, t, False)
    assert revisions.category("S", "2170") == "S21C&D"
    assert revisions.category("C", "4200") == "C41"
    with pytest.raises(ValueError):
        revisions.category("S", "2160")


def test_report_scope_pages_duplicates_and_zero():
    code = census.TIN_M[0]
    q = dict(
        time=["202304"],
        dataset="hs_dist_i",
        commodities=[code],
        countries=["1"],
        measures=[census.CONS],
    )
    row = {
        "countries_label": census.WORLD,
        "time_id": "April 2023",
        "district_label": "All Districts",
        "cty_subco_label": "All Country Subcodes",
        "rate_prov_label": "All Rate Provisions",
        "commodities_label": code + " label (kg)",
        census.CONS: "0",
    }

    def read(rows, **changes):
        raw = dict(
            totalPages=1,
            totalVerticalPages=0,
            totalNodes=len(rows),
            totalRows=1,
            message=None,
            data=rows,
        )
        return census.report_cells({**raw, **changes}, q, census.ORIGINS)

    assert read([row]) == {(202304, code, census.WORLD, census.CONS): 0}
    for mod in [{"totalNodes": 2}, {"totalPages": 2}, {"totalRows": 9}, {"totalVerticalPages": 1}]:
        with pytest.raises(ValueError):
            read([row], **mod)
    for rows in (
        [],
        [row, row],
        [dict(row, time_id="2023")],
        [dict(row, countries_label="China")],
        [dict(row, district_label="One district")],
        [{**row, census.CONS: "-"}],
    ):
        with pytest.raises(ValueError):
            read(rows)


def test_reconciliation_requires_sums_and_explicit_zero():
    code = census.TIN_X[0]

    def series(t):
        return {
            (t, code, census.WORLD, k): v
            for k, v in [(census.TOTAL, 3), (census.DOMESTIC, 3), (census.FOREIGN, 0)]
        }

    monthly, annual = series(202401), series(2024)
    census.reconcile(monthly, annual, [202401], [code])
    bad = annual.copy()
    bad.pop((2024, code, census.WORLD, census.FOREIGN))
    with pytest.raises(ValueError, match="Annual"):
        census.reconcile(monthly, bad, [202401], [code])
    for x, t in [(annual, 2024), (monthly, 202401)]:
        x[t, code, census.WORLD, census.FOREIGN] = 1
    with pytest.raises(ValueError, match="nonadditive"):
        census.reconcile(monthly, annual, [202401], [code])


def test_no_missing_origin_residual():
    ref = {(2018, "g", census.WORLD, census.CONS): 15, (2018, "g", census.CN, census.CONS): 7}
    extra = (2018, "g", "Other", census.CONS)
    assert census.exhaustive({**ref, extra: 8}, ref) == 1
    with pytest.raises(ValueError):
        census.exhaustive({**ref, extra: 7}, ref)
    with pytest.raises(ValueError):
        census.exhaustive({k: 15 for k in ref if k[2] == census.WORLD}, ref)


def test_joint_falls_across_years_against_complete_enumeration():
    # A middle point cannot simultaneously be below and above one.
    assert flows.feasible_falls([(1, 1), (0, 2), (1, 1)], [1, 1]) == (0, 1)
    for ranges in product([(0, 0), (0, 1), (1, 1), (1, 2), (0, 2)], repeat=4):
        paths = list(product(*(range(a, b + 1) for a, b in ranges)))
        for mask in product([False, True], repeat=3):
            score = [
                sum(b < a and keep for (a, b), keep in zip(pairwise(path), mask, strict=True))
                for path in paths
            ]
            assert flows.feasible_falls(ranges, mask) == (min(score), max(score))
    with pytest.raises(ValueError, match="comparison gap"):
        flows.fall_range({5: (12, 16), 29: (15, 15)}, {29})


def test_exports_repeat_same_reference_and_use_coating_once():
    path = [(9, 4)] * 13
    prior = [(4, 2)] + [(0, 0)] * 11
    current = [(1, 2)] * 13
    for a, b in product((0, F(1, 3), 1), repeat=2):
        net = flows.adjust(path, prior, current, a, b)
        assert net[0] == net[-1] == (9 - a + 4 * b, 4 - 2 * a + 2 * b)
        assert net[1] == (9 - a, 4 - 2 * a)
        assert sum(map(sum, net)) == 13 * 13 - 39 * a + 12 * b
    with pytest.raises(ValueError):
        flows.adjust(path, prior, current, -1, 1)


def test_can_bounds_and_cumulative_timing():
    assert cans.change((7, 10), (4, 11)) == [-6, 4]
    assert cans.flat_need((10, 12), (3, 4), (20, 25)) == {
        "opening_at_least": 6,
        "common_cut_for_zero_pct": 60,
    }
    lo, hi = cans.band((25, 27), 5, 7, F(4, 5))
    assert (lo, hi) == (24_000_000 - 7, F(27_500_000) * 5 / 4 + 5)
    with pytest.raises(ValueError):
        cans.band((25, 25), 0, 0, 0)


def test_later_panel_real_scope_and_vintage_change():
    doc = RESULT["later_census"]
    steel = doc["codes_and_revisions"]
    assert (steel["monthly_quantities"], steel["annual_quantities"]) == (83158, 9685)
    assert steel["exact_2026_months"] == 10 and steel["original_offset_months_retained"] == 11
    assert steel["if_rebar_in_A14_instead_exact_2026_months"] == 2
    assert doc["plate_inputs"]["fully_checked_world_cells"] == 62
    assert doc["release_checks_kg_unless_st"]["minus_D2_st"] == [0, 0, -1, 0, -12937]
    current = steel["later"]["selected_all_steel"]
    assert current["loss_kg"] == 238667194
    assert current["matched_kg_by_max_prior_months"]["0"] == 118160831
    assert (
        2 * steel["if_only_coatings_updated"]["matched_kg_by_max_prior_months"]["0"]
        > steel["if_only_coatings_updated"]["loss_kg"]
    )
    assert 2 * current["matched_kg_by_max_prior_months"]["0"] < current["loss_kg"]
    assert doc["monthly_flows"]["initial"]["declines"]["all"]["feasible_falls"] == [25, 35]
    cases = doc["monthly_flows"]["later"]
    assert cases["declines"]["offset"]["feasible_falls"] == [4, 5]
    assert cases["examples_kg"]["202402"]["china"] < 0 < cases["examples_kg"]["202404"]["china"]
    assert cases["examples_kg"]["202106"]["trailing"]["12"]["range"][0] > 0
    assert cases["examples_kg"]["202402"]["trailing"]["12"]["range"][1] < 0
    alternative = doc["weirton_later_short_tons"]["no_china"]
    assert alternative["minimum"]["extra_year_one"] == 349758
    assert alternative["maximum"]["opening_year_one"] == 7221
    assert alternative["reexports_only"]["margin_30"] < 0 < alternative["full"]["margin_30"]


def test_container_imports_do_not_erase_two_contractions():
    result = RESULT["containers"]
    assert (
        result["inputs"]["months"] == 154
        and result["inputs"]["annual_quantities_including_2026_ytd"] == 269
    )
    assert result["human_plus_pet_and_reported_million"]["2025"] == [24602, 24609]
    data = result["trade_stress"]["if_food_coverage_at_least_98_pct"]
    assert data["declines_even_with_trade"] == [2022, 2023]
    assert data["gains_even_with_trade"] == [2020]
    assert data["change_2021_23"][1] == -2547375759
    assert result["calendar_2025"]["mexico"]["excluding_largest_gain"] > 0
    assert result["jan_oct_2026"]["mexico"]["excluding_largest_gain"] < 0
