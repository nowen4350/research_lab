import gzip
import hashlib
from zipfile import ZipFile

import duckdb
import pytest

from data.registries import municipal, north_america, sources


def test_archive_replay(tmp_path):
    raw = tmp_path / "source"
    raw.write_bytes(b"test")
    target = tmp_path / "report.csv.gz"
    expected = dict(bytes=4, sha256=hashlib.sha256(b"test").hexdigest())
    sources.install(raw, target, expected)
    assert sources.verify(target, expected) == target
    target.write_bytes(gzip.compress(b"bad!"))
    with pytest.raises(ValueError, match="differs"):
        sources.install(raw, target, expected)
    assert gzip.decompress(target.read_bytes()) == b"bad!"


def test_shanghai_sequence(monkeypatch):
    monkeypatch.setitem(municipal.SIZES, "Shanghai", (1, 1, 1, 1, 1, 1))
    pages = [""] * 49
    for page in (1, 12, 13, 20, 21, 26):
        pages[page] = "序号 所在区 企业名称\n1上海化学工业区 单位 (上海) 危废重点\n12"
    records = municipal.shanghai(pages)
    assert records[-1] == (
        "Shanghai",
        "environmental_risk",
        1,
        "上海化学工业区",
        "单位 (上海)",
        None,
    )
    pages[26] = "2 某区 单位"
    with pytest.raises(ValueError, match="sequence"):
        municipal.shanghai(pages)


def test_beijing_section(monkeypatch):
    monkeypatch.setitem(municipal.SIZES, "Beijing", (1, 0, 0, 0, 0, 0))
    page = """<tr><td>序号</td><td>区</td><td>代码</td><td>名称</td></tr>
      <tr><td>1</td><td>某区</td><td>002</td><td><p>A&amp;B</p></td></tr>"""
    assert municipal.beijing(page) == [("Beijing", "water", 1, "某区", "A&B", "002")]
    with pytest.raises(ValueError):
        municipal.beijing(page + page)


def test_quoted_csv(tmp_path):
    path = tmp_path / "frs.zip"
    with ZipFile(path, "w") as z:
        z.writestr(
            "NATIONAL_FACILITY_FILE.CSV",
            "REGISTRY_ID,PRIMARY_NAME,CITY_NAME,STATE_CODE,SITE_TYPE_NAME\n"
            '001,"One, Inc",Ville,CA,Site\n',
        )
        z.writestr(
            "NATIONAL_NAICS_FILE.CSV",
            "REGISTRY_ID,PGM_SYS_ACRNM,PGM_SYS_ID,NAICS_CODE,PRIMARY_INDICATOR\n001,X,09,123456,Y\n",
        )
    with duckdb.connect() as db:
        north_america.frs(db, path)
        assert db.sql("SELECT registry_id, primary_name FROM facilities").fetchall() == [
            ("001", "One, Inc")
        ]
