"""Funding source and object-store checks on tiny invented ZIPs."""

import io
import json
from zipfile import ZipFile

import pytest
from warehouse.storage import R2

from data.funding import sources, store
from data.memory_bucket import Bucket

FULL = "FY2024_All_Assistance_Full_20260212.zip"
AGENCY = "FY2024_075_Assistance_Full_20260212.zip"
NIH = "NIH-links-2024.zip"


def example(path, payload=b"example", members=None):
    year, scope = sources.identify(path.name)
    if members is None:
        if scope in sources.TABLES:
            members = [f"RePORTER_{sources.TABLES[scope][1]}_C_FY{year}.csv"]
        else:
            members = [f"FY{year}_{scope}_Assistance_Full_20260215_1.csv"]
    with ZipFile(path, "w") as archive:
        for name in members:
            archive.writestr(name, payload)
    return path


@pytest.fixture
def cloud():
    service = object.__new__(R2)
    service.bucket = "test"
    service.client = Bucket()
    return service


def test_pin_full_partitions_only(tmp_path):
    with pytest.raises(ValueError, match="Empty"):
        sources.pin(tmp_path)
    with pytest.raises(ValueError, match="full assistance"):
        sources.identify("FY(All)_All_Assistance_Delta_20260212.zip")
    example(tmp_path / FULL)
    example(tmp_path / NIH, b"PMID,PROJECT_NUMBER")
    lock = sources.pin(tmp_path)
    assert len(lock["sources"]) == 2
    assert sources.url(FULL) == sources.TREASURY + FULL
    assert sources.url(NIH) == sources.EXPORTER + "linktables/download/2024"
    assert sources.identity(json.loads(sources.encode(lock))) == sources.identity(lock)
    example(tmp_path / AGENCY)
    with pytest.raises(ValueError, match="Overlapping"):
        sources.pin(tmp_path)


@pytest.mark.parametrize(
    ("name", "member"),
    [
        (FULL, "FY2023_All_Assistance_Full_20260215_1.csv"),
        (FULL, "FY2024_All_Assistance_Full_20260215_2.csv"),
        (NIH, "REPORTER_PUBLNK_C_2023.csv"),
        (NIH, "../other.csv"),
    ],
)
def test_wrong_year_or_missing_part(tmp_path, name, member):
    example(tmp_path / name, members=[member])
    with pytest.raises(ValueError, match="Unexpected"):
        sources.pin(tmp_path)


def test_no_partial_fallback_or_overwrite(tmp_path):
    example(tmp_path / FULL)
    lock = sources.pin(tmp_path)
    target = tmp_path / "copy"
    with pytest.raises(ValueError, match="Missing"):
        sources.acquire(lock, target)
    with pytest.raises(ValueError, match="Unexpected source"):
        sources.acquire(lock, target, lambda p, _: p.write_bytes(b"partial"))
    assert not list(target.iterdir())
    (target / FULL).write_bytes(b"old")
    with pytest.raises(ValueError, match="Unexpected source"):
        sources.acquire(lock, target, lambda *_: pytest.fail("unexpected download"))
    assert (target / FULL).read_bytes() == b"old"


def test_resume_reuse_and_restore(cloud, tmp_path):
    example(tmp_path / FULL)
    example(tmp_path / NIH, b"other")
    lock = sources.pin(tmp_path)
    cloud.client.fail = store.blob(lock["sources"][NIH])
    with pytest.raises(OSError, match="failure"):
        store.publish(cloud, lock, tmp_path)
    assert len(cloud.client.data) == 1
    assert store.receipt(lock) not in cloud.client.data
    cloud.client.fail = store.blob(lock["sources"][FULL])
    store.publish(cloud, lock, tmp_path)
    store.publish(cloud, lock, tmp_path)
    assert len(cloud.client.data) == 3
    restored = tmp_path / "restore"
    store.restore(cloud, lock, restored)
    assert sources.pin(restored) == lock
    example(tmp_path / NIH, b"next revision")
    updated = sources.pin(tmp_path)
    store.publish(cloud, updated, tmp_path)
    assert len(cloud.client.data) == 5
    store.verify(cloud, lock)
    del cloud.client.data[store.blob(lock["sources"][NIH])]
    with pytest.raises(ValueError, match="missing ZIP"):
        store.publish(cloud, lock, restored)


def test_expiration_and_budget_stop_before_writes(cloud, tmp_path, monkeypatch):
    example(tmp_path / NIH)
    lock = sources.pin(tmp_path)
    cloud.client.rules.append({"Status": "Enabled", "Expiration": {"Days": 2}, "Prefix": "keep/"})
    with pytest.raises(ValueError, match="expiration"):
        store.publish(cloud, lock, tmp_path)
    cloud.client.rules.pop()
    monkeypatch.setattr(store, "LIMIT", 1)
    with pytest.raises(ValueError, match="limit"):
        store.publish(cloud, lock, tmp_path)
    assert not cloud.client.data


def test_wrong_bytes_cannot_be_committed(cloud, tmp_path):
    example(tmp_path / NIH)
    lock = sources.pin(tmp_path)
    row = lock["sources"][NIH]
    cloud.client.data[store.blob(row)] = (b"x" * row["bytes"], {"sha256": row["sha256"]})
    with pytest.raises(ValueError, match="Unexpected object"):
        store.publish(cloud, lock, tmp_path)
    assert store.receipt(lock) not in cloud.client.data
    assert sources.hashes(io.BytesIO((tmp_path / NIH).read_bytes())) == row
