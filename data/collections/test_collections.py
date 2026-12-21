import io
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from data.collections import __main__ as cli
from data.collections import fetch, release
from data.collections import store as storage
from data.funding.sources import hashes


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
    row = hashes(io.BytesIO(data))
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
        row.update(hashes(io.BytesIO(data)))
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
