"""Invented records only."""

from pathlib import Path

import domestic_output as study
import duckdb
import pytest


@pytest.fixture
def db():
    with duckdb.connect() as db:
        db.execute("ATTACH ':memory:' AS base")
        yield db


def load_trade(db, goods):
    db.execute("""CREATE TABLE base.hs92_country_product_year_6(country_iso3_code VARCHAR,
        product_hs92_code VARCHAR, year INT, import_value BIGINT, export_value BIGINT)""")
    db.execute(
        "CREATE TABLE base.product_hs92(product_hs92_code VARCHAR, product_name_short VARCHAR)"
    )
    for code, shares in goods.items():
        db.execute("INSERT INTO base.product_hs92 VALUES (?, ?)", [code, code])
        for year, share in shares.items():
            m = round(share * 1e9)
            db.execute(
                "INSERT INTO base.hs92_country_product_year_6 VALUES ('USA', ?, ?, ?, ?)",
                [code, year, m, 10**9 - m],
            )
    db.execute(Path(study.HERE / "trade.sql").read_text())


def years(early, late):
    return dict(zip((1995, 1996, 1997, 2022, 2023, 2024), early + late, strict=True))


def test_reversal_needs_every_year(db):
    steady = years([0.2] * 3, [0.95] * 3)
    missing = {y: s for y, s in steady.items() if y != 2023}
    load_trade(
        db,
        {
            "840001": steady,
            "840002": years([0.2, 0.2, 0.6], [0.95] * 3),
            "840003": missing,
            "840004": years([0.95] * 3, [0.95] * 3),
            "100001": steady,
        },
    )
    found = study.trade(db)
    assert [r["code"] for r in found["reversals"]] == ["840001"]
    assert (found["products"], found["complete"]) == (4, 3)
    assert found["average_reversals"] == 2
    assert found["high_in_all_six_years"] == 1


@pytest.mark.parametrize(
    ("values", "supply", "trade", "use"),
    [
        ((20, 80, 10), 0.8, 80 / 90, 80 / 90),
        ((0, 80, 0), 1, 1, 1),
        ((None, 80, 0), None, 1, None),
        ((20, None, 5), None, None, None),
        ((20, 80, 30), 0.8, 80 / 110, None),
        ((20, 80, None), 0.8, None, None),
    ],
)
def test_unknown_output_never_becomes_zero(values, supply, trade, use):
    assert study.balance(*values) == pytest.approx({"supply": supply, "trade": trade, "use": use})


def test_sheet_keeps_blanks_and_skips_other_sectors():
    rows = [
        ("Title", None, None),
        ("Code", "Commodity Description", "T007 "),
        (315000, "Invented clothing", None),
        ("33712N", "Invented furniture", 7),
        (111200, "Invented crops", 5),
        ("T017", "Total", 12),
    ]
    assert study.sheet(rows, ("T007",)) == {
        "315000": {"name": "Invented clothing", "T007": None},
        "33712N": {"name": "Invented furniture", "T007": 7},
    }


def load_minerals(db, series):
    db.execute("""CREATE TABLE base.minerals(chapter VARCHAR, section VARCHAR, commodity VARCHAR,
        country VARCHAR, statistics VARCHAR, detail VARCHAR, unit VARCHAR, period VARCHAR,
        raw VARCHAR)""")
    for name, values in series:
        for period, raw in enumerate(values, 2021):
            db.execute(
                """INSERT INTO base.minerals VALUES (?, 'Salient', ?, 'United States',
                'Production', 'Production', 'tons', ?, ?)""",
                [name, name, str(period), raw],
            )
    db.execute(Path(study.HERE / "minerals.sql").read_text())


def test_withheld_and_missing_are_not_zero(db):
    load_minerals(
        db,
        [
            ("none", ["—"] * 5),
            ("stopped", ["W"] * 4 + ["0"]),
            ("withheld", ["W"] * 5),
            ("unavailable", ["NA"] * 4 + [None]),
            ("made", ["1,200", "<5", ">95", "3.5", "10"]),
        ],
    )
    found = study.minerals(db)
    assert (found["zero_all_years"], found["zero_latest"]) == (1, 2)
    assert (found["withheld_latest"], found["unknown_latest"], found["positive_latest"]) == (
        1,
        1,
        1,
    )
    assert [r["chapter"] for r in found["series_with_zero"]] == ["none", "stopped"]


def test_two_values_in_one_period_stop_the_run(db):
    load_minerals(db, [("same", ["—"] * 5), ("same", ["10"] * 5)])
    with pytest.raises(ValueError, match="Several USGS values"):
        study.minerals(db)


def test_new_reversal_needs_a_reviewed_parent():
    with pytest.raises(ValueError, match="Review the BEA parents"):
        study.parents([{"code": "000000"}], {})
