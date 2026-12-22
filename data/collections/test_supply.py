import gzip
import io
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import fetch, supply
from data.collections.build import materialize
from data.collections.catalog import GROUPS
from data.durable import hashes


def test_sec_inventory(monkeypatch):
    monkeypatch.setattr(supply, "PARTS", {"a": hashes(b"a"), "b": hashes(b"b")})
    assert supply.pack({"a": b"a", "b": b"b"}) == supply.pack({"b": b"b", "a": b"a"})
    for parts in ({"a": b"a"}, {"a": b"a", "b": b"c"}):
        with pytest.raises(ValueError, match="shards"):
            supply.pack(parts)


def test_suppressed_value(tmp_path):
    raw = (
        "MCS chapter,Section,Commodity,Country,Statistics,Statistics_detail,Unit,Year,Value,"
        "Notes,Is critical mineral 2025,Other notes\n"
        "EXAMPLE,Salient Statistics—United States,X,US,Production,X,tons,2025,W,withheld,Yes,\n"
    )
    source = GROUPS["minerals-v1"]["minerals"]
    data = fetch.packed({source.member: raw.encode("cp1252")})
    with ZipFile(io.BytesIO(data)) as z, duckdb.connect() as db:
        materialize(db, "minerals", z, source, tmp_path)
        assert db.execute("select section,raw from minerals").fetchone() == (
            "Salient Statistics—United States",
            "W",
        )


def test_storm_gzip(tmp_path):
    source = GROUPS["storms-v1"]["storms2022"]
    header = ",".join(supply.STORM_FIELDS.split(",")).replace("\n", "").replace(" ", "")
    row = "1,2,AL,01,2022,Flood,C,001,Example,start,end,UTC,0K,0K"
    data = fetch.packed({source.member: gzip.compress(f"{header}\n{row}\n".encode())})
    with ZipFile(io.BytesIO(data)) as z, duckdb.connect() as db:
        materialize(db, "storms2022", z, source, tmp_path)
        assert db.execute("select state_fips,cz_fips from storms2022").fetchone() == ("01", "001")
