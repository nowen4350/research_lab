"""Offline accounting identities and attempts to overturn the claims comparison."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
from intake import (
    LEDGER,
    comparison,
    expense_band,
    lemonade,
    lot,
    nova,
    occupation,
    quarters,
    results,
    rounding,
    rows,
    verify_archive,
)


@pytest.fixture
def ledger():
    return json.loads(LEDGER.read_text())


@pytest.fixture
def cells(ledger):
    return rows(ledger["documents"])


def test_annual_and_three_route_reconciliation(cells):
    x = nova(cells)
    by_year = x["annual"]
    assert [v["other"] for v in by_year.values()] == [2_106_000, 1_380_100, 1_372_700]
    assert [v["automatic"] for v in by_year.values()] == [1_494_000, 2_319_900, 3_927_300]
    assert x["own_manual_2025"] == 1_197_800
    assert x["third_party_2025"] == 174_900
    assert x["own_manual_2025"] + x["third_party_2025"] == by_year[2025]["other"]
    assert x["excess_if_using_peak"] == 577_700
    assert x["fewer_other_at_2024_volume"] == 421_800
    assert x["more_other_from_growth"] == 414_400
    assert 1_372_700 * (1 + x["extra_other_minutes_to_erase_decline_pct"] / 100) == 1_380_100


def test_scope_change_reverses_the_index(cells):
    x = nova(cells)
    assert [a["service_cost_rmb"] for a in x["annual"].values()] == [
        106_279_000,
        95_564_000,
        156_380_000,
    ]
    prior = x["annual"][2024]["cost_per_review_index_rmb"]
    assert 14 < x["cost_per_review_index_change_pct"] < 15
    assert x["acquisition_stress_rmb_per_review"][200_000] < prior
    assert x["acquisition_stress_rmb_per_review"][1_000_000] > prior
    assert x["za_selected_purchases_vs_provider_sales_rmb"] == {
        2024: [416_831_000, 427_046_000],
        2025: [421_078_000, 443_225_000],
    }


def test_rounding_independently_enumerates_all_16_corners(cells):
    changes = [
        F(n25 * (10_000 - rate25) - n24 * (10_000 - rate24), 10_000)
        for n24, n25, rate24, rate25 in product(
            (3_650_000, 3_750_000), (5_250_000, 5_350_000), (6265, 6275), (7405, 7415)
        )
    ]
    limits = rounding(cells)
    assert limits["change_in_other_cases"] == [min(changes), max(changes)] == [-43_500, 28_700]
    lo, hi = limits["if_growth_measured_separately_change_pct"]
    assert -1 < lo < hi < 0
    assert min(limits["volume_rounding_only_cost_index_change_pct"]) > 11


def test_disagreement_is_fatal(ledger, cells):
    with pytest.raises(ValueError, match="reconcile"):
        nova(cells | {"external": (F(4),)})
    with pytest.raises(ValueError, match="margin"):
        nova(cells | {"review_revenue": (144_376, 22, 139_175, 15, 288_705, 22)})
    with pytest.raises(ValueError, match="growth"):
        rounding(cells | {"growth": (F(70),)})
    docs = ledger["documents"]
    marker = next(c for c in docs["za-supplier.pdf"]["checks"] if c.get("key") == "cases_cn")
    marker["text"] = "3.6 3.7 5.4"
    with pytest.raises(ValueError, match="Chinese"):
        results(ledger)


def test_reports_are_distinct_from_unobserved_payment_count(cells):
    x = lemonade(cells)
    assert x["reported_occurrences"] == {"22": 478_581, "25": 1_058_219}
    assert x["accident_year_factor"] < F(5, 2)
    assert x["automated_notices_minus_full_per_10000"] == 4100
    assert x["pet_rate_if_all_automation_is_pet_pct"] * 963_770 == 55 * 1_058_219
    assert x["per_claim_decline_lower_pct_if_same_volume_basis"] == pytest.approx(51.639164)


def test_constant_dollars_fit_five_third_quarters_but_fail_adjacent_quarters(cells):
    data = quarters(cells)
    assert len(data) == 14
    thirds = [data[0], *data[1::4]]
    assert [round(1830 / g) for g, _ in thirds] == [13, 11, 9, 7, 5]
    lo, hi = expense_band(thirds)
    assert lo < F("18.3") < hi
    floor, ceiling = expense_band(data[1:])
    assert floor == F("18.18075") > F("17.19975") == ceiling
    assert expense_band([data[1]])[0] == floor
    assert expense_band([data[2]])[1] == ceiling
    assert lemonade(cells)["minimum_q3_to_q4_2023_fall_usd"] == 981_000
    # One point of reporting error instead of half admits a common $18m.
    assert all(abs(1800 / g - p) < 1 for g, p in data)
    lo, hi = expense_band(data[1:], 1)
    assert lo < 18 < hi


def test_duplicated_quarters_must_agree(cells):
    with pytest.raises(ValueError, match="Inconsistent"):
        quarters(cells | {"lae_26_letter": (6, 6, 6, 5, 5)})
    with pytest.raises(ValueError, match="disagreement"):
        quarters(cells | {"gep25": (F("274.7"), F("221.1"))})
    with pytest.raises(ValueError):
        quarters(cells | {"gep_25_letter": ()})


def test_task_overlap_uses_marginals_only(ledger):
    spec = ledger["reused"]["onet.zip"]
    assert occupation(spec) == [F("80.08"), F("85.32")]
    spec["rows"][0][2] = 0
    with pytest.raises(ValueError, match="rating"):
        occupation(spec)


def test_selection_boundary_and_supplier_rents(cells):
    x = comparison(cells)
    low, high = x["short_first"].values()
    switch = x["low_route_long_cases_to_win"]
    assert switch == 637
    assert low["cost"] == F("11505.5")
    assert lot(10_000, 2000, 5500, switch - 1)["cost"] > high["cost"]
    assert high["cost"] == F("9597.41") > x["low_route_after_switch"]["cost"]
    assert list(x["higher_route_contribution_at_binding_price"].values()) == [
        F("6402.59"),
        F("1908.09"),
        0,
    ]
    assert x["all_short_and_long_eligible"]["saving_pct"] == F("93.65")
    assert 7 < x["already_automated_saving_pct"][7410] < 8


def test_extra_recurring_cost_can_erase_the_entire_reach_advantage(cells):
    surcharge = comparison(cells)["higher_route_extra_fee_per_file_to_tie"]
    assert surcharge == F("0.190809")
    lower = lot(10_000, 2000, 5500, 0)
    for extra in (surcharge - F("0.000001"), surcharge, surcharge + F("0.000001")):
        higher = lot(10_000, 2000, 7410, 0, overhead=F("0.1") + extra)
        assert higher["cost"] - lower["cost"] == 10_000 * (extra - surcharge)


def test_individual_files_match_every_small_allocation():
    # Every length and assignment vector through six files, including zero and full automation.
    checked = 0
    for size in range(1, 7):
        for work in product((1, 4), repeat=size):
            for mask in product((0, 1), repeat=size):
                pairs = list(zip(work, mask, strict=True))
                long_selected = pairs.count((4, 1))
                actual = lot(size, work.count(4), sum(mask), long_selected)
                expected = sum(F(v, 1000 if eligible else 1) + F(1, 10) for v, eligible in pairs)
                assert actual["cost"] == expected
                checked += 1
    assert checked == 5460


@pytest.mark.parametrize("invalid", [(0, 0, 0, 0), (10, 1, 10, 0), (5, 1, 2, 2), (5, 0, -1, 0)])
def test_impossible_cases(invalid):
    with pytest.raises(ValueError):
        lot(*invalid)


def test_archive_is_required_and_changed_bytes_fail(tmp_path, ledger):
    assert len(ledger["documents"]) == 11
    assert sum(len(d["checks"]) for d in ledger["documents"].values()) == 72
    with pytest.raises(FileNotFoundError):
        verify_archive(tmp_path, ledger)
    folder = tmp_path / ledger["directory"]
    folder.mkdir(parents=True)
    name = next(iter(ledger["documents"]))
    (folder / name).write_bytes(b"wrong file")
    with pytest.raises(ValueError, match="Changed input"):
        verify_archive(tmp_path, ledger)


def test_private_copy_has_to_match_the_named_release(tmp_path, ledger):
    ledger["reused"]["onet.zip"]["original_path"] = "unrelated"
    with pytest.raises(ValueError, match="named release"):
        verify_archive(tmp_path, ledger)
