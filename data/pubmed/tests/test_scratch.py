import base64
import hashlib
import io
import re
import sys
from unittest.mock import Mock

import duckdb
import pyarrow.parquet as pq
import pytest
from warehouse import __main__ as cli
from warehouse import scratch, storage


def rule(days, **kwargs):
    return (
        dict(Status="Enabled", Filter={"Prefix": f"{days}d/"}, Expiration={"Days": days}) | kwargs
    )


def bucket(rules):
    store = storage.R2.__new__(storage.R2)
    store.bucket = "lab-example"
    client = store.client = Mock()
    client.get_bucket_lifecycle_configuration.return_value = {"Rules": rules}
    client.get_paginator.return_value.paginate.return_value = []
    return store


@pytest.mark.parametrize("days", storage.TIERS)
def test_expiring_parquet_roundtrip(days, capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = bucket(
        [
            rule(1),
            rule(7),
            rule(30),
            rule(1, Filter={"Prefix": "evidence/"}),
            {"Status": "Enabled", "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 2}},
        ]
    )
    saved = {}

    def upload(**kw):
        body = kw["Body"].read()
        md5 = hashlib.md5(body)
        assert kw["Bucket"] == "lab-example" and kw["IfNoneMatch"] == "*"
        assert kw["ContentMD5"] == base64.b64encode(md5.digest()).decode()
        assert kw["Metadata"]["pubmed-snapshot"] == "sample"
        assert re.fullmatch(rf"{days}d/pubmed/scratch/[0-9a-f]{{32}}.parquet", kw["Key"])
        saved[kw["Key"]] = body
        store.client.head_object.return_value = {
            "ContentLength": len(body),
            "ETag": md5.hexdigest(),
            "Expiration": "provider-expiry",
        }

    store.client.put_object.side_effect = upload
    with duckdb.connect() as db:
        query = db.sql("select i as pmid, [i, i+1] as tags from range(16400) t(i)")
        scratch.save(query, store, days, "sample")
    (key,) = saved
    stdout, stderr = capsys.readouterr()
    assert stdout.strip() == "r2://lab-example/" + key
    assert "16400 rows" in stderr and "provider-expiry" in stderr
    store.client.head_object.assert_called_once_with(Bucket="lab-example", Key=key)
    pf = pq.ParquetFile(io.BytesIO(saved[key]))
    assert pf.num_row_groups == 3
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    table = pf.read()
    assert table.num_rows == 16400 and table["tags"][-1].as_py() == [16399, 16400]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "rules",
    [
        [],
        [rule(1, Status="Disabled")],
        [rule(7)],
        [rule(1, Expiration={"Days": 7})],
        [rule(1, Filter={"And": {"Prefix": "1d/", "Tags": []}})],
        [rule(1), rule(7, Filter={"Prefix": ""})],
        [rule(1), rule(7, Filter={"Prefix": "1d/pubmed/scratch/x"})],
    ],
)
def test_missing_or_conflicting_lifecycle_blocks_upload(rules):
    store = bucket(rules)
    with pytest.raises(ValueError, match="expiration"):
        store.put_scratch(io.BytesIO(b"test"), 1, "sample")
    store.client.put_object.assert_not_called()


def test_shared_space_limit(monkeypatch):
    store = bucket([rule(1)])
    monkeypatch.setattr(storage, "LIMIT", 100)
    listing = store.client.get_paginator.return_value.paginate
    listing.side_effect = lambda Bucket, Prefix: [
        {"Contents": [{"Key": Prefix + "1", "ETag": "x", "Size": 20}]},
        {"Contents": [{"Key": Prefix + "2", "ETag": "y", "Size": 5}]},
    ]
    inventory = store.inventory()
    assert {c.kwargs["Prefix"] for c in listing.call_args_list} == {
        "pubmed/",
        "1d/pubmed/",
        "7d/pubmed/",
        "30d/pubmed/",
    }
    assert len(inventory) == 8
    with pytest.raises(ValueError, match="above"):
        storage.required([storage.Object("new", 1, "z")], inventory, storage.LIMIT)
    stream = io.BytesIO()
    stream.write(b"x")
    with pytest.raises(ValueError, match="above"):
        store.put_scratch(stream, 1, "sample")
    store.client.put_object.assert_not_called()


def test_empty_or_oversize_never_uploaded(monkeypatch):
    store = Mock()
    with duckdb.connect() as db:
        with pytest.raises(ValueError, match="Empty result"):
            scratch.save(db.sql("select 1 where false"), store, 1, "sample")
        monkeypatch.setattr(scratch, "MAX_BYTES", 64)
        with pytest.raises(ValueError, match="exceeds"):
            scratch.save(db.sql("select * from range(100)"), store, 1, "sample")
    store.put_scratch.assert_not_called()


@pytest.mark.parametrize(
    "args",
    [
        ["query", "--days", "7"],
        ["query", "--scratch", "--days", "2"],
        ["--root", "..", "query", "--scratch"],
    ],
)
def test_bad_cli_combinations(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", ["warehouse", *args])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
