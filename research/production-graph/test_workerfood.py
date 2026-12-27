from calendar import month_abbr

import pytest
from workerfood import LEDGER, RECORD, calendar_2025, extract, read, report


def test_public_replay_and_independent_units():
    frozen = read(RECORD)
    assert report(frozen["inputs"]) == frozen
    day = frozen["person_day"]
    assert day["flour_oz"] == pytest.approx(126.36312561 * 16 / 365)
    bu = (907207 + 49695.147298 - 17486.103315) / 341890 / 365
    assert day["wheat_lb"] == pytest.approx(bu * 60)
    assert day["harvested_ft2_equivalent"] == pytest.approx(bu / 53.2649 * 43560)


def test_uniform_milling_ratio_fails_on_traded_products():
    check = read(RECORD)["grain_check"]
    assert check["uniform_mill_ratio_kbu"] == pytest.approx(936320.003)
    assert check["trade_adjusted_kbu"] == pytest.approx(939416.044)
    assert check["shortcut_error_pct"] == pytest.approx(-0.329571)


def test_reallocation_conserves_the_day_and_does_not_predict_intake():
    out = report(read(RECORD)["inputs"])
    for hours in (7, 8):
        allocated = out["allocation_only"][f"work_hour_of_{hours}"]
        for unit, total in out["person_day"].items():
            assert hours * allocated[unit] == pytest.approx(total)
    after = out["one_coding_hour_saved"]
    assert set(after["fixed_meals_waste_and_restocks_delta"].values()) == {0}
    assert after["actual_incremental_kcal"] is after["observed_food_change"] is None
    assert after["spending_change_alone_delta"] is None


def test_new_flour_output_at_us_mill_mix():
    extra = report(read(RECORD)["inputs"])["separate_mill_scenario"]["quantity_delta"]
    assert extra["wheat_lb"] == pytest.approx(100 / 76.90086166)
    assert extra["harvested_ft2_equivalent"] == pytest.approx(17.724104)


def test_calendar_splice_and_monthly_balances():
    rows = [
        ("2024/25" if month <= 5 else "2025/26", month_abbr[month], 10, 2, 1, 4, 9)
        for month in range(1, 13)
    ]
    assert calendar_2025(rows)["food"] == 108
    with pytest.raises(ValueError, match="January"):
        calendar_2025(rows[1:] + [("2025/26", "Jan", 10, 2, 1, 4, 9)])
    rows[0] = (*rows[0][:-1], 10)
    rows[1] = (*rows[1][:-1], 8)
    with pytest.raises(ValueError, match="Jan food balance"):
        calendar_2025(rows)


@pytest.mark.parametrize(
    "sheet,key,value,issue",
    [
        ("Table29", "population_thousands", 341890000, "population"),
        ("Table01", "harvested_million_acres", 45.488, "Yield"),
        ("Table14", "nonmilled", 0, "Milled food"),
        ("Table28", "extraction_pct", 0.769, "Extraction"),
    ],
)
def test_inconsistent_units_and_boundaries(sheet, key, value, issue):
    inputs = read(RECORD)["inputs"]
    inputs[sheet][key] = value
    with pytest.raises(ValueError, match=issue):
        report(inputs)


def test_wrong_bytes_same_length(tmp_path):
    ledger = read(LEDGER)
    folder = tmp_path / ledger["directory"]
    folder.mkdir(parents=True)
    name = next(iter(ledger["documents"]))
    (folder / name).write_bytes(bytes(ledger["documents"][name]["bytes"]))
    with pytest.raises(ValueError, match=name):
        extract(tmp_path, ledger)
