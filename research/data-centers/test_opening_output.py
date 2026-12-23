from dataclasses import replace

import pytest
from calendar_fleet import Generator
from ledger import read
from opening_output import (
    decompose,
    evaluate,
    kwh,
    opening,
    potential,
    site_groups,
    unchanged,
)


def generator(**kwargs):
    return replace(
        Generator(3, "01", 100_000, "NG", "gas", "OP", 2025, 10, "GT", 80_000, ""), **kwargs
    )


def test_partial_calendar_and_leap_year():
    assert potential([generator()], 2025, 10) == 80_000 * 12 * 31
    assert potential([generator(month=11)], 2025, 10) == 0
    assert potential([generator(month=2)], 2024, 2) == 80_000 * 12 * 29
    assert kwh(-1.234, 2025, 2025) == -1234
    for v in [None, ".", float("nan")]:
        with pytest.raises(ValueError):
            kwh(v, 2025, 2025)
    with pytest.raises(ValueError):
        kwh(0, 2025, 2024)


def test_screen_excludes_expansion_and_duplicate_keys():
    new = generator()
    older = generator(code="old", year=1999)
    steam = generator(code="s", mover="CA")
    plans = site_groups([replace(new, month=8, summer_kw=90_000), steam])
    current = [
        new,
        steam,
        generator(plant=4),
        generator(plant=5),
        generator(plant=6),
        generator(plant=7, mover="IC"),
    ]
    early = [replace(older, plant=5)]
    annual = [site_groups(early), {}, site_groups(current)]
    # A zero prior-year row is evidence of an existing gas site. Keep missing output separate.
    units = {new.key: [("GT", 11), ("GT", 3)], steam.key: [("CA", 15)]}
    out = opening(2025, 12, annual, plans, {4: 0}, {3: 775, 4: 98, 5: 2}, units)
    assert out["screen_kw"] == {
        "included": 200_000,
        "prior_gas": 200_000,
        "missing_output": 100_000,
        "no_gas_turbine": 100_000,
    }
    assert out["page_4_exact_units"] == 1
    paired = out["same_set_scheduled"]
    assert paired["net_kwh"] == 775
    assert (
        paired["plan_date_kwh"] > paired["plan_rating_actual_date_kwh"] > paired["actual_date_kwh"]
    )
    assert out["including_combined_cycle"] == out["new_turbine_sites"]
    assert not opening(
        2025, 12, annual, site_groups([replace(new, code="1"), steam]), {4: 0}, {3: 17}, units
    )["same_set_scheduled"]
    with pytest.raises(ValueError):
        opening(2025, 12, [{}, {}, site_groups([new, new])], {}, {}, {3: 10}, units)


def test_capacity_change_or_temporary_addition_breaks_stability():
    row = generator(year=2018)
    sites = site_groups([row])
    assert unchanged([sites] * 3, 2025) == {3}
    for middle in [
        [replace(row, status="OA")],
        [replace(row, summer_kw=70_000)],
        [replace(row, mover="CT")],
        [row, generator(code="2")],
        [],
    ]:
        assert not unchanged([sites, site_groups(middle), sites], 2025)
    changed = decompose({3: 30, 5: 18, 99999: 2}, {3: 32, 6: 25, 99999: 4}, {3, 5, 6, 99999})
    assert changed["unchanged_units"] == 2
    assert changed["entering_ids"] == 25 and changed["leaving_ids"] == 18
    assert changed["total"] == 11 and changed["aggregate_row_change"] == 2


def test_all_completed_years_account_for_output():
    data = read("output-results.json")
    stock = read("calendar-results.json")["completed_years"]
    assert evaluate(data["years"]) == data["full_years_pooled"]
    for year, entry in data["years"].items():
        new = entry["openings"]
        assert new["all_start_kw"] == sum(new["screen_kw"].values())
        assert new["page_4_exact_units"] <= new["all_starts"]
        if year == "2026":
            assert new["through_month"] == 10 and "change_kwh" not in entry
            continue
        assert new["all_start_kw"] == stock[year]["gas"]["revised_gross"]
        change = entry["change_kwh"]
        assert change["total"] == (
            change["same_id"]
            + change["entering_ids"]
            - change["leaving_ids"]
            + change["aggregate_row_change"]
        )
    data["years"]["2024"]["openings"]["through_month"] = 10
    with pytest.raises(ValueError):
        evaluate(data["years"])
