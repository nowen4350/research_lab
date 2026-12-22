"""Small invented records for the imaging and market readers."""

import io
import json
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import cache, imaging, indicators, markets
from data.collections.catalog import GROUPS


def test_cxr_uses_radiograph_and_keeps_empty_reads():
    data = b"""<root xmlns="urn:test"><ResponseHeader>
    <CTSeriesInstanceUid>1</CTSeriesInstanceUid><CXRSeriesInstanceUid>2</CXRSeriesInstanceUid>
    <TaskDescription>CXR read</TaskDescription></ResponseHeader>
    <CXRreadingSession/><CXRreadingSession><servicingRadiologistID>anonymous</servicingRadiologistID>
    <unblindedRead><noduleID>A</noduleID><characteristics><confidence>3</confidence>
    </characteristics></unblindedRead></CXRreadingSession></root>"""
    report, sessions, marks = imaging.parse_report(data, "test.xml")
    assert report["series_uid"] == "2"
    assert len(sessions) == 2 and len(marks) == 1
    assert marks[0]["ordinal"] == 2 and json.loads(marks[0]["characteristics"]) == {
        "confidence": "3"
    }


def test_empty_dicom_rejected():
    with ZipFile(io.BytesIO(), "w") as archive, pytest.raises(ValueError, match="Empty"):
        imaging.dicom(archive, "1")


def test_streaming_csv_preserves_zeros_and_quoted_comma(tmp_path):
    source = GROUPS["medicaid-v1"]["sdud2025"]
    path = tmp_path / "test.zip"
    data = b'NDC,description\r\n00001234567,"a, b"\r\n'
    cache.pack_stream(io.BytesIO(data), path, source)
    with ZipFile(path) as archive, duckdb.connect() as db:
        assert archive.read(source.member) == data
        markets.materialize(db, "sdud2025", archive, tmp_path)
        assert db.sql("FROM sdud2025").fetchall() == [("00001234567", "a, b")]


def test_comtrade_rejects_partial_page():
    source = GROUPS["medical-imports-v1"]["import3004"]
    with ZipFile(io.BytesIO(), "w") as archive:
        archive.writestr(source.member, '{"count":2,"data":[{}]}')
        with pytest.raises(ValueError, match="Incomplete"):
            indicators.materialize(None, "import3004", archive, source)


def test_biliary_selection_matches_permissions():
    from data.collections import health_pmc

    chosen = json.loads(health_pmc.SELECTION.with_name("biliary-selection.json").read_bytes())
    assert len(chosen["articles"]) == 193
    assert all(row[1] in health_pmc.LICENSES for row in chosen["articles"].values())
