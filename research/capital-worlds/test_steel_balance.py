"""Flow conservation, coverage, deadline and digest checks. Real PDFs run with 'check'."""

import json
from itertools import product
from pathlib import Path
from zipfile import ZipFile

import pytest
import steel_balance as model
import steel_balance_sources as src
import steel_balance_trade as customs

R = json.loads(model.PUBLIC.read_text())


@pytest.mark.parametrize("matches", [0, 2])
def test_market_quantity_cannot_use_value_row_or_duplicate(matches):
    row = "Amount.. *** *** *** ▲*** ▲*** ▲***\n"
    table = (
        "Table C-1\nheader\nU.S. consumption quantity:\n"
        + matches * row
        + "U.S. consumption value:\n"
        + row
    )
    with pytest.raises(ValueError, match="Bad C-1 row U.S. consumption quantity"):
        src.c1(table, "header", 3)


def test_pins_and_private_names():
    mapping = src.pins()
    assert len(mapping) == R["input_paths"]
    assert sum(key.endswith(".zip") and key.startswith("trade-forecast/") for key in mapping) == 94
    local_zips = {
        Path(key).name
        for key in mapping
        if key.startswith("steel-balance/") and key.endswith(".zip")
    }
    assert sum(n.startswith("steelf-excel_") for n in local_zips) == 60
    assert local_zips == {n for n in local_zips if n.startswith("steelf-excel_")} | {
        f"veg{y}.zip" for y in (16, 17, 19, 20, 23, 24, 25, 26)
    } | {"bis.zip", "quant232.zip", "quant18.zip"}
    assert all("steelp-" not in key and "1304.zip" not in key for key in mapping)
    assert {x.split("/")[0] for x in mapping} == {"trade-forecast", "steel-balance"}
    assert all(
        Path(".local", x).is_relative_to(".local") and ".." not in Path(x).parts for x in mapping
    )
    assert ".local/" in (src.HERE.parents[1] / ".gitignore").read_text().splitlines()


def test_corrupt_input_fails_before_parsing(tmp_path):
    key = next(iter(src.pins()))
    path = tmp_path / key
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    with pytest.raises(ValueError, match="digest"):
        src.verify(tmp_path)


def test_missing_tin_and_malformed_zip_are_rejected(tmp_path):
    path = tmp_path / "example.zip"
    for member in ("pstldata.txt", "fstldata.txt"):
        with ZipFile(path, "w") as f:
            f.writestr(member, b"")
        with pytest.raises(ValueError):
            customs.read_month(path, 96)


def test_missing_and_ambiguous_preserved():
    for text in (
        "Quantity ***",
        "Quantity --",
        "Quantity 1\nQuantity 2",
        "Amount 3",
        "Quantity 1.4",
    ):
        with pytest.raises(ValueError):
            src.readings(text, "Quantity", 1)
    assert model.subset([1] * 12 + [None, 2]) == [4, 4, 4, 2, None, 1, 2]
    assert R["domestic_coils_short_tons"]["G1"][4] is None


def test_no_future_reuse_cross_grade_or_skipping_other_drops():
    x = [
        {"a": (-3, 0), "b": (0, 6)},
        {"a": (0, 8), "b": (0, 0)},
        {"a": (-2, -4), "b": (-7, 0)},
        {"a": (-8, 0), "b": (0, 0)},
    ]
    assert list(customs.credits(x, 2)) == [
        {"a": 0, "b": 0},
        {"a": 0, "b": 0},
        {"a": 2, "b": 6},
        {"a": 2, "b": 0},
    ]
    assert list(customs.credits(x, 1))[-1]["a"] == 0
    assert list(customs.credits(x, 1))[2]["b"] == 0


def test_generated_flows_conserve_mass():
    # All three-month sequences with both signs, zero, partial use and expiration.
    for seq in product(product((-2, 0, 1), (-1, 0, 2)), repeat=3):
        changes = [{"x": p} for p in seq]
        exact = [max(0, min(-c, r)) for c, r in seq]
        assert [d["x"] for d in customs.credits(changes, 0)] == exact
        for k in (1, 2):
            receipts = used = 0
            for i, row in enumerate(customs.credits(changes, k)):
                c, r = seq[i]
                receipts += max(0, r)
                used += row["x"]
                assert used <= receipts and 0 <= row["x"] <= max(0, -c)


def test_screens_use_the_original_denominator():
    d = R["screen"]
    assert (d["offset_months"], d["comparisons"]) == (11, 82)
    panel = d["selected_all_steel"]
    assert panel["loss_kg"] - panel["matched_kg_by_max_prior_months"]["0"] == 115051049
    both = d["selected_two_coatings"]
    assert both["loss_kg"] - both["matched_kg_by_max_prior_months"]["0"] == 33786187
    assert d["selected_two_coatings_china_falls"] == 7
    assert d["of_which_two_coatings_also_offset"] == 4


def test_inventory_accounting_and_comparators():
    f = R["tmp_short_tons"]
    p = f["periods"]
    assert p["2020"]["build"] is p["2020"]["residual"] is None
    for key, start in zip(src.FINAL[1:], ("2020", "2021", "2021", "2022"), strict=True):
        r = p[key]
        assert r["end"] - p[start]["end"] == r["build"]
        assert r["inbound"] == r["us_shipments"] + r["build"] + r["residual"]
        lo, hi = r["non_us_outer_range"]
        assert lo <= r["residual"] <= hi
    b = f["bridges"]["2023H1"]
    assert b["change_us"] == 29539 and b["change_us_fixed_build"] == -97068
    assert b["minus_change_build"] == 126607
    assert p["2023H1"]["end"] - p["2022H1"]["end"] != -b["minus_change_build"]
    a = R["directions"]
    assert a["preliminary"]["china_delivered"][1] == a["final"]["china_delivered"][3] == "-"
    assert a["preliminary"]["market"][1] != a["final"]["market"][3]


def test_ratio_units_and_rounding():
    assert model.non_us(177585, 622598, 142, 2) == [505, 4914]
    assert model.non_us(157295, 652137, 120, 2) == [536, 6004]
    with pytest.raises(ValueError):
        model.non_us(157295, 652137, 240, 2)
    with pytest.raises(ValueError):
        model.non_us(1, 1, 0, 2)


def test_grade_and_apparent_totals_are_not_added():
    q = R["domestic_coils_short_tons"]
    assert q["G1"][-1] + q["G2"][-1] - q["G1"][-2] - q["G2"][-2] == -43876
    assert q["G2"][4] - q["G2"][3] == -25909
    assert q["both_q2_2020_to_2023"] == [113998, 107870, 110159, 66283]
    s = R["tccss_annual_short_tons_2021_to_2023"]
    assert s[0] - s[1] == 172270 and s[1] - s[2] == 432283


def test_demand_normalization_and_its_reversal():
    d = R["proxy_signed_gap_short_tons"]
    assert d["2021-2022"]["all"] < 0 < d["2021-2022"]["pet"]
    assert d["2022-2023"]["all"] == 263842
    for base, target in (("2021", "2022"), ("2022", "2023")):
        row = d[f"{base}-{target}"]
        assert row["human"] < row["all"] < row["pet"]


def test_buyer_bound_is_attained_both_ways():
    assert model.unfilled(75000, 7500) == 67500
    assert model.unfilled(75000, 7500, replacement=67500) == 0
    assert model.unfilled(75000, 7500, stock=67500) == 0
    assert model.unfilled(75000, 7500, need_cut=67500) == 0
    assert model.unfilled(75000, 7500, stock=67501) == 0
    with pytest.raises(ValueError):
        model.unfilled(75000, 7500, -1)
