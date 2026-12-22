from zipfile import ZipFile

import duckdb
import pytest

from data.collections import inputs


def test_prefix_ranges_and_exceptions():
    assert inputs.expand("11113-6, 11119") == ["11113", "11114", "11115", "11116", "11119"]
    assert inputs.expand("23*") == inputs.expand("n.a.") == []
    with pytest.raises(ValueError):
        inputs.expand("11113-1")


def test_ambiguous_not_collapsed():
    with duckdb.connect() as db:
        db.execute("""CREATE TABLE naics AS SELECT * FROM (VALUES
            ('111111'),('222222'),('333333')) t(code);
            CREATE TABLE prefixes AS SELECT * FROM (VALUES
            ('a','111'),('a','11'),('b','22'),('c','222')) t(industry,prefix);""")
        inputs.crosswalk(db)
        assert db.execute("FROM crosswalk ORDER BY code,industry").fetchall() == [
            ("111111", "a", 1),
            ("222222", "b", 2),
            ("222222", "c", 2),
            ("333333", None, 0),
        ]


def test_negative_rows_retained():
    with duckdb.connect() as db:
        db.execute("""CREATE TABLE current_material_quantity_per_plant AS
        SELECT * FROM (VALUES ('-2'),('0'),('5')) t(kg_per_plant)""")
        inputs.quarantine(db)
        assert db.execute("FROM excluded_plant_rows").fetchall() == [("-2",)]
        assert db.execute("FROM current_material_quantity_per_plant ORDER BY 1").fetchall() == [
            ("0",),
            ("5",),
        ]


def test_mine_counts(tmp_path):
    with ZipFile(tmp_path / "test.zip", "w") as z:
        z.writestr(
            "Mines.txt",
            "STATE|CURRENT_MINE_TYPE|CURRENT_MINE_STATUS|PRIMARY_SIC_CD|PRIMARY_SIC|NAME\n"
            'XX|Surface|"Active"|01|test|one\nXX|Surface|"Active"|01|test|two\n',
        )
    with duckdb.connect() as db, ZipFile(tmp_path / "test.zip") as z:
        inputs.mine_counts(db, z)
        assert db.execute("FROM mine_counts").fetchall() == [
            ("XX", "Surface", "Active", "01", "test", 2)
        ]
