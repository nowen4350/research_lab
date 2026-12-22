"""Offline checks for the additional loaders and streamed archive path."""

import io
import json
from zipfile import ZipFile

import duckdb
import pytest
from openpyxl import Workbook

from data.collections import __main__ as cli
from data.collections import cache, expansion, fetch, release, store
from data.collections.catalog import GROUPS
from data.durable import hashes


def test_release_inventories():
    for group in GROUPS:
        if group == "geography-v1":
            continue  # Derived locally from us-v1.
        path = cli.published(group)
        lock = json.loads(path.read_bytes())
        release.validate(lock)
        assert release.group_name(lock) == group
        assert all(v > 0 for v in lock["counts"].values())


def test_stream_roundtrip_and_corruption(tmp_path, monkeypatch):
    from warehouse.storage import R2

    from data.memory_bucket import Bucket

    cloud = object.__new__(R2)
    cloud.bucket = "research"
    cloud.client = Bucket()
    original = fetch.packed({"directory/file.tab": b"text", "empty": b""})
    monkeypatch.setattr(expansion, "request", lambda url: io.BytesIO(original))
    lock = cache.refresh(tmp_path, None, None, "publog-v1")
    assert lock["counts"] == {"publog": 2}
    store.remote(cloud, lock, tmp_path, "publish")
    raw = next(tmp_path.glob("*.zip"))
    raw.write_bytes(b"damage")
    store.remote(cloud, lock, tmp_path, "restore")
    assert raw.read_bytes() == original
    cache.local(tmp_path, lock, "build")
    with duckdb.connect() as db:
        cache.attach(db, tmp_path, lock, "snapshot")
        assert db.sql("SELECT count(*) FROM snapshot.publog").fetchall() == [(2,)]
        with pytest.raises(duckdb.Error, match="(?i)read.only"):
            db.execute("DELETE FROM snapshot.publog")
        with pytest.raises(ValueError, match="Invalid SQL identifier"):
            cache.attach(db, tmp_path, lock, "bad alias")
    cli.query(tmp_path, lock, [], "SELECT count(*) FROM base.publog")
    with pytest.raises(ValueError, match="single SELECT"):
        cli.query(tmp_path, lock, [], "DELETE FROM base.publog")
    with pytest.raises(ValueError, match="alias"):
        cli.query(tmp_path, lock, ["bad"], "SELECT 1")
    with pytest.raises(ValueError, match="limit"):
        release.copy_stream(io.BytesIO(original), tmp_path / "small", len(original) - 1)


def test_trade_preserves_partner_code(tmp_path):
    book = Workbook()
    book.active.title = "country"
    months = [
        "JAN",
        "FEB",
        "MAR",
        "APR",
        "MAY",
        "JUN",
        "JUL",
        "AUG",
        "SEP",
        "OCT",
        "NOV",
        "DEC",
        "YR",
    ]
    book.active.append(
        ["year", "CTY_CODE", "CTYNAME", *[side + m for side in "IE" for m in months]]
    )
    book.active.append(["2025", "0003", "Group", *range(26)])
    path = tmp_path / "archive.zip"
    book.save(path)
    with duckdb.connect() as db, ZipFile(path) as archive:
        expansion.trade(db, archive)
        assert db.execute("select partner_code, IYR, EYR from trade").fetchall() == [
            ("0003", 12, 25)
        ]


def test_openalex_edges_preserve_external_targets():
    work = {
        "id": "W1",
        "title": "test",
        "ids": {},
        "doi": None,
        "publication_year": 2020,
        "cited_by_count": 4,
        "referenced_works": ["W2", "W3"],
    }
    page = json.dumps({"results": [work]}).encode()
    with duckdb.connect() as db, ZipFile(io.BytesIO(fetch.packed({"p": page}))) as archive:
        expansion.works(db, archive)
        assert db.execute("select count(*) from citations").fetchone() == (2,)
        assert db.execute("select pmid from works").fetchone() == (None,)
    with (
        duckdb.connect() as db,
        ZipFile(io.BytesIO(fetch.packed({"p": page, "q": page}))) as archive,
        pytest.raises(ValueError, match="Overlapping"),
    ):
        expansion.works(db, archive)


def test_changed_patent_shard():
    with ZipFile(io.BytesIO(), "w") as z, pytest.raises(ValueError, match="shard changed"):
        expansion.add_part(z, "part", b"data", hashes(b"xxxx"))


def test_contract_parts(tmp_path):
    from data.collections import procurement

    columns = [
        field.strip()
        for field in procurement.CONTRACT_FIELDS.replace(
            "CAST(federal_action_obligation AS DECIMAL(24,2)) AS obligation",
            "federal_action_obligation",
        ).split(",")
    ]
    row = dict.fromkeys(columns, "example")
    row.update(awarding_agency_code="097", federal_action_obligation="-1.20")
    csv = (",".join(columns) + "\n" + ",".join(row.values()) + "\n").encode()
    data = fetch.packed({f"Contracts_Full_{i}.csv": csv for i in range(2)})
    with duckdb.connect() as db, ZipFile(io.BytesIO(data)) as archive:
        procurement.read_files(db, "contracts", archive, tmp_path)
        assert db.execute(
            "SELECT count(*) FROM contracts WHERE awarding_agency_code='097' AND obligation=-1.20"
        ).fetchone() == (2,)


def test_search_keeps_repeated_subaward_ids_and_page_order():
    from data.collections import procurement

    row = {
        "prime_award_generated_internal_id": "award",
        "Prime Award Recipient UEI": "A",
        "Prime Recipient Name": "Example",
        "Sub-Award ID": "same",
        "Sub-Awardee Name": "Example 2",
        "Sub-Recipient UEI": "B",
        "Sub-Award Date": "2025-01-01",
        "Sub-Award Amount": 12.34,
    }
    pages = {
        str(i): json.dumps({"page_metadata": {"page": i}, "results": [row] * 100}).encode()
        for i in range(1, 11)
    }
    with duckdb.connect() as db, ZipFile(io.BytesIO(fetch.packed(pages))) as archive:
        procurement.load_sample(db, archive)
        assert db.execute("""
            SELECT count(*),count(distinct subaward_id),count(distinct (page,position))
            FROM subawards WHERE subaward_amount=12.34
        """).fetchone() == (1000, 1, 1000)


def test_treasury_job(monkeypatch):
    from data.collections import procurement

    prefix = "https://files.usaspending.gov/generated_downloads/"
    status = "https://api.usaspending.gov/api/v2/download/status?file_name=example.zip"
    responses = iter(
        [
            {"status_url": status},
            {"status": "running"},
            {"status": "finished", "file_url": prefix + "example.zip", "total_rows": 12},
            {"status_url": status},
            {"status": "failed"},
        ]
    )

    def respond(request, timeout):
        if isinstance(request, str):
            assert request == status
        else:
            assert json.loads(request.data) == procurement.ORDER
        return io.BytesIO(json.dumps(next(responses)).encode())

    monkeypatch.setattr(procurement, "urlopen", respond)
    monkeypatch.setattr(procurement.time, "sleep", lambda _: None)
    assert procurement.export_url() == (prefix + "example.zip", 12)
    with pytest.raises(ValueError, match="failed"):
        procurement.export_url()


def test_subaward_export_count(tmp_path, monkeypatch):
    from data.collections import procurement

    csv = (
        "prime_award_unique_key,prime_award_piid,prime_award_awarding_agency_code,"
        "prime_awardee_uei,prime_awardee_name,prime_award_naics_code,"
        "subaward_sam_report_id,subaward_number,subaward_amount,subaward_action_date,"
        "subawardee_uei,subawardee_name,subaward_description,subaward_sam_report_last_modified_date\n"
        "prime,001,097,p,Example,000001,r,002,10.50,2025-01-01,s,Example2,test,2025-01-02\n"
    )
    data = fetch.packed({"All_Contracts_Subawards_1.csv": csv.encode()})
    monkeypatch.setattr(expansion, "request", lambda url: io.BytesIO(data))
    monkeypatch.setattr(procurement, "export_url", lambda: ("example", 1))
    lock = cache.refresh(tmp_path, None, None, "subawards-v1")
    assert lock["counts"] == {"subawards": 1}
    monkeypatch.setattr(procurement, "export_url", lambda: ("example", 2))
    with pytest.raises(ValueError, match="Row count differs"):
        cache.refresh(tmp_path, lock, None)
