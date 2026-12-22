import io
from zipfile import ZipFile

import duckdb
import pytest
from openpyxl import Workbook

from data.collections import enduses
from data.collections.catalog import GROUPS


def test_shared_quantity_and_range():
    sheet = Workbook().active
    sheet.append(["End use", "NAICS", "Quantity"])
    sheet.append(["Sector", None, 30])
    sheet.append(["Use", "334, 334413 , 334", 30])
    sheet.append(["Scrap", "3314(14-92)", "W"])
    tables = enduses.tables([sheet])
    assert [r["code"] for r in tables["industry_links"]] == ["334", "334413"]
    assert [r["row_no"] for r in tables["end_uses"]] == [3, 4]
    assert len(tables["source_rows"]) == 4
    assert tables["source_rows"][2]["cells"] == '["Use", "334, 334413 , 334", 30]'
    assert tables["end_uses"][1]["code_raw"] == "3314(14-92)"
    sheet.append(["Changed", "333-9"])
    with pytest.raises(ValueError, match="NAICS expression"):
        enduses.tables([sheet])


def test_yearbook_preserves_flags_and_units(tmp_path):
    source = GROUPS["yearbook-v1"]["capacity"]
    with ZipFile(io.BytesIO(), "w") as archive, duckdb.connect() as db:
        archive.writestr(source.member, "commodity,quantity,units\nGas,W,m³\n".encode("cp1252"))
        enduses.materialize(db, "capacity", archive, source, tmp_path)
        assert db.sql("FROM capacity").fetchall() == [("Gas", "W", "m³")]
