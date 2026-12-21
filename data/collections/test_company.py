"""Synthetic checks for company snapshots and the distinction between owners and cases."""

from zipfile import ZipFile

import duckdb
import pytest

from data.collections import gleif, trademarks
from data.collections.release import file_hashes


def test_edition():
    members = [m for key in trademarks.PACKS for m in trademarks.members(key)]
    assert len(set(members)) == len(members) == 19
    assert set(members) == set(trademarks.PARTS)
    assert {p.split("/")[1] for p in members} == trademarks.ROWS.keys()
    assert not set(members) & {
        "data/case_file/data_1.parquet",
        "data/case_file/data_2.parquet",
        "data/owner/data_2.parquet",
        "data/statement/data_4.parquet",
    }


@pytest.mark.parametrize("table", ["case_file", "owner"])
def test_applicants(tmp_path, monkeypatch, table):
    name = f"data/{table}/data_0.parquet"
    path = tmp_path / "rows.parquet"
    fields = trademarks.FIELDS[table].split(",")
    columns = ", ".join(f"'01' AS {column}" for column in fields)
    with duckdb.connect() as db:
        db.execute(f"COPY (SELECT {columns} FROM range(2)) TO ? (FORMAT PARQUET)", [str(path)])
        monkeypatch.setattr(trademarks, "PARTS", {name: file_hashes(path)})
        monkeypatch.setitem(trademarks.PACKS, "marks", [table])
        monkeypatch.setitem(trademarks.ROWS, table, 2)
        with ZipFile(tmp_path / "input.zip", "w") as z:
            z.write(path, name)
        with ZipFile(tmp_path / "input.zip") as z:
            if table == "case_file":
                with pytest.raises(ValueError, match="Duplicate"):
                    trademarks.materialize(db, "marks", z, tmp_path)
            else:
                trademarks.materialize(db, "marks", z, tmp_path)
                assert db.execute("SELECT count(*) FROM owner").fetchone() == (2,)
                monkeypatch.setitem(trademarks.PARTS[name], "sha256", "0" * 64)
                with pytest.raises(ValueError, match="content"):
                    trademarks.materialize(db, "marks", z, tmp_path)


def test_reporting_exception(tmp_path, monkeypatch):
    member = gleif.BATCH + "repex-golden-copy.csv"
    content = "LEI,Exception.Category," + ",".join(f"Exception.Reason.{i}" for i in range(1, 6))
    with ZipFile(tmp_path / "input.zip", "w") as z:
        z.writestr(member, content + "\n00000000000000000001,category,reason,,,,\n")
    with duckdb.connect() as db, ZipFile(tmp_path / "input.zip") as z:
        monkeypatch.setitem(gleif.FILES, "repex", ("a", 1, ""))
        gleif.materialize(db, "repex", z, tmp_path)
        assert db.execute("SELECT lei,reason FROM repex").fetchone() == (
            "00000000000000000001",
            "reason",
        )
