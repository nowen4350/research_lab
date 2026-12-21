import io
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from data.collections import __main__ as cli
from data.collections import fetch, release
from data.collections import store as storage
from data.durable import hashes


def test_public_lock_and_private_files():
    lock = json.loads(cli.DEFAULT.read_bytes())
    release.validate(lock)
    assert len(lock["sources"]) == 6
    assert lock["counts"]["matched_counties"] == 3142
    names = [".local/collections/cache.zip", "cache/" + "f" * 64 + ".zip", "sample-v1.duckdb"]
    subprocess.run(["git", "check-ignore", "-q", names[0]], check=True)
    for name in names[1:]:
        subprocess.run(["git", "check-ignore", "-q", name], check=True)
    lock["sources"]["bea"]["sha256"] = "../outside"
    with pytest.raises(ValueError, match="Invalid source"):
        release.validate(lock)


def test_zip_install(tmp_path):
    data = fetch.packed({"health.csv": b"abc"})
    assert data == fetch.packed({"health.csv": b"abc"})
    row = hashes(data)
    path = tmp_path / "health.zip"
    release.install(path, data, row)
    with pytest.raises(ValueError, match="Unexpected archive"):
        release.install(path, data[:-1], row)
    assert path.read_bytes() == data


def test_whole_bucket_limit(tmp_path):
    lock = json.loads(cli.DEFAULT.read_bytes())
    client = Mock()
    client.get_bucket_lifecycle_configuration.return_value = {"Rules": []}
    client.get_paginator.return_value.paginate.return_value = [
        {"Contents": [{"Size": storage.CAP - 100}]},
        {"Contents": [{"Size": 2}]},
    ]
    store = SimpleNamespace(client=client, bucket="research")
    assert storage.inventory(store) == storage.CAP - 98
    with pytest.raises(ValueError, match="1 TB"):
        cli.remote(store, lock, tmp_path, "publish")
    client.put_object.assert_not_called()


def test_selective_ranges(monkeypatch):
    data = fetch.packed(dict.fromkeys(fetch.DELTAS, b"delta"))

    def respond(req, timeout):
        assert req.get_header("If-match") == "v1"
        start = int(req.get_header("Range").split("=")[1].split("-")[0])
        stream = io.BytesIO(data[start:])
        stream.headers = {"Content-Range": f"bytes {start}-{len(data) - 1}/{len(data)}"}
        stream.status = 206
        return stream

    monkeypatch.setattr(fetch, "urlopen", respond)
    assert fetch.partial("https://example.org/file.zip", len(data), "v1") == data
    with pytest.raises(ValueError, match="range"):
        fetch.partial("https://example.org/file.zip", len(data) + 1, "v1")


def test_interrupted_publication_and_cache_repair(tmp_path):
    from warehouse.storage import R2

    from data.memory_bucket import Bucket

    cloud = object.__new__(R2)
    cloud.bucket = "research"
    cloud.client = Bucket()
    original = json.loads(cli.DEFAULT.read_bytes())
    for name, row in original["sources"].items():
        data = fetch.packed({name: name.encode()})
        row.update(hashes(data))
        (tmp_path / (row["sha256"] + ".zip")).write_bytes(data)
    cloud.client.fail = ".json.gz"
    with pytest.raises(OSError):
        cli.remote(cloud, original, tmp_path, "publish")
    assert len(cloud.client.data) == 6
    cloud.client.fail = None
    cli.remote(cloud, original, tmp_path, "publish")
    saved = list(cloud.client.data)
    assert len(saved) == 7 and saved[-1].endswith(".json.gz")
    cli.remote(cloud, original, tmp_path, "publish")
    assert list(cloud.client.data) == saved
    restore = tmp_path / "restored"
    restore.mkdir()
    cache = next(tmp_path.glob("*.zip"))
    (restore / cache.name).write_bytes(b"damaged")
    cli.remote(cloud, original, restore, "restore")
    for archive in tmp_path.glob("*.zip"):
        assert (restore / archive.name).read_bytes() == archive.read_bytes()
    cloud.client.data[saved[-1]] = b"broken", {}
    with pytest.raises(OSError):
        cli.remote(cloud, original, restore, "verify")


def test_add_csv_group_without_changing_old_lock(tmp_path, monkeypatch):
    import duckdb

    from data.collections import cache, catalog

    old = json.loads(cli.DEFAULT.read_bytes())
    digest = release.identity(old)
    assert digest == "968feee54415b205528000884efa46beca2d3cce8df44e3a98549fe5b159305a"
    source = catalog.Source(
        "https://example.org/sample.csv",
        {"example": "length(code)=5"},
        "source.csv",
        transport="plain",
    )
    monkeypatch.setitem(catalog.GROUPS, "demo-v1", {"example": source})
    release.validate(old)
    replies = Mock(side_effect=[io.BytesIO(b"code\n00123\n"), io.BytesIO(b"code\n00999\n")])
    monkeypatch.setattr(fetch, "urlopen", replies)
    first = cache.refresh(tmp_path, None, None, "demo-v1")
    second = cache.refresh(tmp_path, first, ["example"])
    assert first["counts"] == second["counts"] == {"example": 1}
    assert release.identity(first) != release.identity(second)
    for lock, code in [(second, "00999"), (first, "00123")]:
        cache.local(tmp_path, lock, "build")
        dbpath = tmp_path / f"{release.identity(lock)}-v{catalog.RECIPE}" / "data.duckdb"
        modified = dbpath.stat().st_mtime_ns
        cache.local(tmp_path, lock, "build")
        assert modified == dbpath.stat().st_mtime_ns
        with duckdb.connect(str(dbpath), read_only=True) as db:
            assert db.execute("FROM example").fetchall() == [(code,)]
    with pytest.raises(ValueError, match="same collection"):
        cache.refresh(tmp_path, first, ["example"], "us-v1")
    assert replies.call_count == 2
    with duckdb.connect(str(dbpath)) as db:
        db.execute("UPDATE example SET code = '11111'")
    with pytest.raises(ValueError, match="changed DuckDB"):
        cache.local(tmp_path, lock, "build")


def test_subset_uses_only_requested_archives(tmp_path):
    from data.collections import cache, catalog

    lock = json.loads(cli.DEFAULT.read_bytes())
    for name, contents in {
        "areas": b"GEOID_ZCTA5_20|GEOID_COUNTY_20|AREALAND_PART\n00123|01001|12\n",
        "points": b"GEOID\tINTPTLAT\tINTPTLONG\n00123\t30\t-85\n",
    }.items():
        data = fetch.packed({catalog.GEOGRAPHY[name].member: contents})
        row = lock["sources"][name]
        row.update(hashes(data))
        (tmp_path / (row["sha256"] + ".zip")).write_bytes(data)
    small = cache.subset(tmp_path, lock, "geography-v1")
    assert small["counts"] == {"areas": 1, "points": 1}
    assert set(small["sources"]) == {"points", "areas"}
    with pytest.raises(ValueError, match="Missing sources"):
        cache.subset(tmp_path, small, "us-v1")
    del small["sources"]["points"]
    with pytest.raises(ValueError, match="source set"):
        release.validate(small)


def test_logistics_database_has_no_scratch_dependencies(tmp_path):
    from zipfile import ZipFile

    import duckdb

    from data.collections.build import logistics

    nested = {}
    for name, base in zip(fetch.DELTAS, ["cage_code", "niin"], strict=True):
        nested[name] = fetch.packed(
            {
                f"IMD/TabDB/PUB_LOG/Temp/{base}.{suffix}": data
                for suffix, data in [("add", b"000000001\n"), ("chg", b"000000002\n"), ("del", b"")]
            }
        )
    with duckdb.connect() as db, ZipFile(io.BytesIO(fetch.packed(nested))) as z:
        logistics(db, z, tmp_path)
        assert db.execute("FROM items ORDER BY niin").fetchall() == [
            ("add", "000000001"),
            ("chg", "000000002"),
        ]
        assert (
            db.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal").fetchall() == []
        )


def test_same_provider_data_different_zip_keeps_old_identity(tmp_path, monkeypatch):
    from zipfile import ZipFile

    from data.collections import cache, catalog

    source = catalog.GEOGRAPHY["areas"]
    raw = b"same source bytes" * 30
    old = io.BytesIO()
    with ZipFile(old, "w") as z:
        z.writestr(source.member, raw)
    data = old.getvalue()
    current = fetch.packed({source.member: raw})
    assert current != data
    prior = {"url": source.url, **hashes(data)}
    (tmp_path / (prior["sha256"] + ".zip")).write_bytes(data)
    monkeypatch.setattr(cache, "download", lambda _: (current, {}))
    assert cache.acquire(tmp_path, source, prior) == prior
    assert len(list(tmp_path.glob("*.zip"))) == 1
