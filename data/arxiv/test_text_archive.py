"""End-to-end checks with small invented papers, byte ranges and a memory-only bucket."""

import hashlib
import io
import json
import sys
from dataclasses import replace
from types import SimpleNamespace

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import ranking
import text_archive as archive
import text_mirror as mirror
import text_reader as reader
import text_search as search
import text_source as source
import text_store as storage
from botocore.exceptions import ClientError
from text_reader import ObjectReader, cached_text, locate, read_local, read_text
from warehouse.storage import R2


class Bucket:
    def __init__(self):
        self.data = {}
        self.rules = [{"Status": "Enabled", "Filter": {"Prefix": "1d/"}, "Expiration": {"Days": 1}}]
        self.fail = None
        self.ranges = []
        self.downloads = []

    def get_bucket_lifecycle_configuration(self, **kwargs):
        return {"Rules": self.rules}

    def get_paginator(self, operation):
        assert operation == "list_objects_v2"
        return self

    def paginate(self, Prefix, **kwargs):
        for key, (data, _) in self.data.items():
            if key.startswith(Prefix):
                yield {
                    "Contents": [
                        {"Key": key, "Size": len(data), "ETag": hashlib.md5(data).hexdigest()}
                    ]
                }

    def put_object(self, Key, Body, Metadata, IfNoneMatch, **kwargs):
        assert Key.startswith("keep/") and IfNoneMatch == "*"
        if self.fail and Key.endswith(self.fail):
            raise OSError("test failure")
        if Key in self.data:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 412}}, "PutObject")
        self.data[Key] = (Body.read(), Metadata)

    def head_object(self, Key, **kwargs):
        data, meta = self.data[Key]
        return {
            "ETag": '"' + hashlib.md5(data).hexdigest() + '"',
            "ContentLength": len(data),
            "Metadata": meta,
        }

    def get_object(self, Key, Range=None, IfMatch=None, **kwargs):
        info = self.head_object(Key)
        body = self.data[Key][0]
        if Range:
            assert IfMatch == info["ETag"]
            self.ranges.append(Range)
            lo, hi = map(int, Range.removeprefix("bytes=").split("-"))
            assert 0 <= lo <= hi < len(body)
            info["ContentRange"] = f"bytes {lo}-{hi}/{len(body)}"
            body = body[lo : hi + 1]
        return {**info, "Body": io.BytesIO(body)}

    def download_fileobj(self, bucket, key, out, *, Config):
        assert bucket == "test" and not Config.use_threads
        assert Config.max_bandwidth == 12 * 1024**2
        assert key.startswith("keep/")
        self.downloads.append(key)
        data = self.data[key][0]
        if self.fail and key.endswith(self.fail):
            out.write(data[:4])
            raise OSError("connection lost")
        out.write(data)


def paper_file(name, ids, *, texts=None):
    texts = texts or ["Some invented words for " + i for i in ids]
    t = pa.table(
        {
            "arxiv_id": ids,
            "title": [f"An invented title for {i}" for i in ids],
            "text": texts,
            "division": [name.split("/")[0]] * len(ids),
            "year": [2020] * len(ids),
            "word_count": [len(s.split()) for s in texts],
        }
    )
    data = io.BytesIO()
    pq.write_table(t, data, row_group_size=1, compression=None)
    payload = data.getvalue()
    return source.Part(name, len(payload), hashlib.sha256(payload).hexdigest()), payload


@pytest.fixture
def local(monkeypatch):
    blobs = dict(
        [
            paper_file("cs/2020/part-0000.parquet", ["first", "second"]),
            paper_file(
                "math/2020/part-0000.parquet", ["last", "blank"], texts=["Second heading", ""]
            ),
        ]
    )
    parts = list(blobs)
    pin = json.dumps(
        {p.name: [p.size, p.sha256] for p in parts}, sort_keys=True, separators=(",", ":")
    )
    monkeypatch.setattr(source, "TREE", hashlib.sha256(pin.encode()).hexdigest())
    monkeypatch.setattr(source, "PARTS", len(parts))
    monkeypatch.setattr(source, "SIZE", sum(map(len, blobs.values())))
    monkeypatch.setattr(archive, "PAPERS", 4)
    store = object.__new__(R2)
    store.bucket = "test"
    store.client = Bucket()
    return store, parts, lambda p: io.BytesIO(blobs[p])


class Response(io.BytesIO):
    def __init__(self, body, headers, status=200):
        super().__init__(body)
        self.headers = headers
        self.status = status


def test_listing_pagination_and_pins(local):
    _, parts, _ = local
    pages = []

    def get(req, timeout):
        i = len(pages)
        pages.append(req.full_url)
        p = parts[i]
        link = f'<{source.LISTING}&cursor=1>; rel="next"' if i == 0 else ""
        record = dict(type="file", path=p.name, size=p.size, lfs={"oid": p.sha256})
        return Response(json.dumps([record]).encode(), {"Link": link})

    assert source.listing(get) == parts and len(pages) == 2
    with pytest.raises(ValueError, match="differs"):
        source.validate([parts[0], parts[0]])
    with pytest.raises(ValueError, match="listing"):
        source.validate([replace(parts[0], size=1), parts[1]])
    with pytest.raises(ValueError, match="source file"):
        replace(parts[0], name="../other.parquet")
    with pytest.raises(ValueError, match="pagination"):
        source.listing(
            lambda *_args, **_kw: Response(b"[]", {"Link": '<https://other.invalid/>; rel="next"'})
        )


def test_range_resume_and_rejection(local):
    _, parts, download = local
    p = parts[0]
    data = download(p).getvalue()
    seen = []

    def get(req, timeout):
        start = 0 if not seen else 17
        seen.append(req.headers["Range"])
        chunk = data[:17] if start == 0 else data[17:]
        return Response(chunk, {"Content-Range": f"bytes {start}-{p.size - 1}/{p.size}"}, 206)

    with source.fetch(p, get, lambda seconds: None) as buf:
        assert buf.read() == data
    assert seen == ["bytes=0-", "bytes=17-"]
    for bad, reason in [
        (Response(data, {"Content-Range": "wrong"}, 206), "range"),
        (Response(data + b"x", {}), "exceeded"),
        (Response(data[::-1], {}), "checksum"),
    ]:
        with pytest.raises(ValueError, match=reason):
            source.fetch(p, lambda *_args, r=bad, **_kw: r)


@pytest.mark.parametrize(
    "scope",
    [
        {"Prefix": "keep/"},
        {"Filter": {"Prefix": storage.PREFIX + "papers/math/"}},
        {"Filter": {"And": {"Prefix": "keep/arxiv/"}}},
        {"Filter": {}},
    ],
)
def test_expiration_prevents_all_writes(local, tmp_path, scope):
    store, parts, download = local
    store.client.rules.append({"Status": "Enabled", "Expiration": {"Days": 90}, **scope})
    with pytest.raises(ValueError, match="expiration"):
        storage.transfer_parts(store, tmp_path, parts, download=download)
    assert not store.client.data


def test_reserved_prefix_and_non_expiring_rules(local):
    store, _, _ = local
    store.client.rules.extend(
        [
            {"Status": "Enabled", "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 2}},
            {"Status": "Disabled", "Expiration": {"Days": 1}, "Prefix": "keep/"},
            {"Status": "Enabled", "Expiration": {"Days": 7}, "Prefix": "keep/archive-other/"},
        ]
    )
    storage.preflight(store)
    with pytest.raises(ValueError, match="keep"):
        storage.preflight(store, "1d/arxiv/")
    with pytest.raises(ValueError, match="path"):
        storage.put(store, "a.parquet", io.BytesIO(), None, None, prefix="1d/")
    assert not store.client.data


def test_immutable_resume_manifest_restore_and_locate(local, tmp_path):
    store, parts, download = local
    bucket = store.client
    bucket.fail = parts[1].name
    with pytest.raises(OSError, match="test failure"):
        storage.transfer_parts(store, tmp_path, parts, workers=1, download=download)
    assert len(bucket.data) == 1 and not (tmp_path / archive.MANIFEST).exists()
    bucket.fail = None
    assert storage.transfer_parts(store, tmp_path, parts, download=download) == 1
    assert storage.transfer_parts(store, tmp_path, parts, download=None) == 0
    # Another host can rebuild missing pieces from the verified private objects.
    assert storage.transfer_parts(store, tmp_path / "fresh", parts, download=None) == 0
    with pytest.raises(ValueError, match="row counts"):
        archive.commit(store, tmp_path, parts, expected=8)
    assert len(bucket.data) == 2
    result = archive.commit(store, tmp_path, parts, expected=4)
    assert result["summary"]["empty_texts"] == 1
    assert list(bucket.data)[-1] == storage.PREFIX + storage.MANIFEST
    dst = tmp_path / "reading"
    verified = archive.verify(store, dst)
    assert (verified["objects"], verified["papers"], verified["distinct_ids"]) == (4, 4, 4)
    assert set(f.name for f in dst.iterdir()) == {archive.MANIFEST, archive.INDEX}
    row, info = locate(dst, "second")
    text, stats = read_text(store, row, info)
    assert text == "Some invented words for second" and stats["requests"] == 1
    assert row["row_group"] == 1 and row["row_index"] == 0
    with pytest.raises(ValueError, match="missing or ambiguous"):
        locate(dst, "unknown")
    with pytest.raises(ValueError, match="incomplete"):
        read_text(store, *locate(dst, "blank"))
    with pytest.raises(ValueError, match="ID does not match"):
        read_text(store, {**row, "arxiv_id": "something else"}, info)
    with pytest.raises(ValueError, match="already committed"):
        archive.commit(store, tmp_path, parts, expected=4)
    bucket.data.pop(storage.PREFIX + "papers/" + parts[0].name)
    with pytest.raises(ValueError, match="missing objects"):
        archive.verify(store, dst)


def test_wrong_content_never_completes(local, tmp_path):
    store, parts, download = local
    storage.transfer_parts(store, tmp_path, parts, download=download)
    key = storage.PREFIX + "papers/" + parts[0].name
    data, meta = store.client.data[key]
    store.client.data[key] = (data[::-1], meta)
    with pytest.raises(ValueError, match="changed R2 file"):
        archive.commit(store, tmp_path, parts, expected=4)
    assert storage.PREFIX + storage.MANIFEST not in store.client.data


def test_readers_reject_wrong_release_or_locator(local, tmp_path):
    store, parts, download = local
    storage.transfer_parts(store, tmp_path, parts, download=download)
    m = archive.commit(store, tmp_path, parts, expected=4)
    manifest = tmp_path / archive.MANIFEST
    manifest.write_bytes(archive.encode({**m, "revision": "wrong"}))
    with pytest.raises(ValueError, match="release"):
        locate(tmp_path, "first")
    manifest.write_bytes(archive.encode(m))
    path = tmp_path / archive.INDEX
    path.write_bytes(path.read_bytes()[::-1])
    with pytest.raises(ValueError, match="locator"):
        locate(tmp_path, "first")
    with pytest.raises(ValueError, match="conflict"):
        archive.verify(store, tmp_path)


def test_citation_backup_is_private_and_checked_before_use(local, tmp_path, monkeypatch):
    store, _, _ = local
    original = tmp_path / ranking.COUNTS
    pq.write_table(pa.table({"arxiv_id": ["sample"], "citation_count": [2]}), original)
    data = original.read_bytes()

    def matches(file):
        if file.read_bytes() != data:
            raise ValueError("Unexpected counts")

    monkeypatch.setattr(ranking, "check_counts", matches)
    ranking.backup(store, original)
    key = ranking.BACKUP + ranking.COUNTS
    assert list(store.client.data) == [key] and key.startswith("keep/")
    assert ranking.recover(store, tmp_path / "fresh").read_bytes() == data
    store.client.data[key] = (data[::-1], store.client.data[key][1])
    with pytest.raises(ValueError, match="Unexpected object"):
        ranking.recover(store, tmp_path / "broken")
    assert not (tmp_path / "broken" / ranking.COUNTS).exists()


def test_cache_reuses_and_validates_requested_text(tmp_path):
    row = {"arxiv_id": "math/0000001", "text_bytes": 3}
    details = {"requests": 3, "bytes_fetched": 1024}
    paper, first = cached_text(tmp_path, row, lambda: ("x²", details))
    assert paper.read_text() == "x²" and first == details
    assert paper.parent.parent == tmp_path / "cache"
    assert cached_text(tmp_path, row, None) == (paper, {"requests": 0, "bytes_fetched": 0})
    paper.write_text("y²")
    with pytest.raises(ValueError, match="checksum"):
        cached_text(tmp_path, row, None)

    def fail():
        raise OSError("missing")

    with pytest.raises(OSError, match="missing"):
        cached_text(tmp_path, {"arxiv_id": "missing"}, fail)
    assert len(list((tmp_path / "cache").iterdir())) == 1


def test_incomplete_locator_cannot_commit(local, tmp_path):
    store, parts, download = local
    storage.transfer_parts(store, tmp_path, parts, download=download)
    path = storage.segment_path(tmp_path, parts[0])
    piece = pq.read_table(path)
    bad = piece.set_column(
        piece.column_names.index("row_group"), "row_group", pa.array([0, 0], type=pa.int32())
    )
    pq.write_table(bad, path)
    with pytest.raises(ValueError, match="positions"):
        archive.commit(store, tmp_path, parts, expected=4)
    assert storage.PREFIX + storage.MANIFEST not in store.client.data


def test_large_object_selective_read(local):
    store, _, _ = local
    body = "Manual text " * 100_000
    p, data = paper_file("math/2020/part-0001.parquet", ["a", "b"], texts=[body, "Answer"])
    meta = archive.hashes(data)
    segment = storage.locator(io.BytesIO(data), p, meta["md5"])
    storage.put(store, "papers/" + p.name, io.BytesIO(data), p.sha256, meta["md5"])
    text, stats = read_text(store, segment.to_pylist()[1], meta)
    assert text == "Answer" and 0 < stats["bytes_fetched"] < len(data) // 5
    assert 1 < stats["requests"] <= 4
    with ObjectReader(store, p.name, p.size, meta["md5"]) as source_file:
        source_file.seek(-4, 2)
        assert source_file.read() == b"PAR1" and source_file.read() == b""
        with pytest.raises(ValueError, match="Negative"):
            source_file.seek(-1)


def test_ranking_preserves_ties_and_missing_counts(tmp_path):
    files = []
    for i, table in enumerate(
        [
            {"arxiv_id": ["a", "b", "c", "d"]},
            {
                "arxiv_id": ["a", "b", "c", "z"],
                "citation_count": [12, 12, 1, 999],
                "reference_count": [13, 15, 2, 999],
            },
            {
                "arxiv_id": ["a", "c", "d"],
                "text_bytes": [5, 0, 10],
                "word_count": [1, 0, 2],
                "part": ["sample"] * 3,
                "row_group": [0] * 3,
                "row_index": [0, 1, 2],
            },
        ]
    ):
        f = tmp_path / f"data{i}.parquet"
        pq.write_table(pa.table(table), f)
        files.append(str(f))
    with duckdb.connect(str(tmp_path / "book.duckdb")) as db:
        ranking.create_views(db, [files[0]], files[1], files[2])
    with duckdb.connect(str(tmp_path / "book.duckdb"), read_only=True) as db:
        result = ranking.describe(db)
        assert (result["catalog"], result["selected"], result["selected_readable"]) == (4, 3, 1)
        assert db.sql(
            "SELECT citation_rank,tied FROM top_million ORDER BY list_position"
        ).fetchall() == [(1, 2), (1, 2), (3, 1)]
        assert db.sql("SELECT arxiv_id,citation_count FROM readable ORDER BY 1").fetchall() == [
            ("a", 12),
            ("d", None),
        ]
    with pytest.raises(ValueError, match="Citation counts"):
        ranking.check_counts(files[1])


def test_cutoff_ties_distinguish_position_from_coverage():
    with duckdb.connect() as db:
        db.execute("""
            CREATE VIEW papers AS SELECT * FROM (VALUES
                (1, 50, 1, true, true), (2, 2, 1, false, false),
                (3, 1, 4, true, true), (4, 1, 4, true, false),
                (5, 1, 4, true, true), (6, 1, 4, true, true)
            ) t(list_position, citation_count, tied, in_markdown, has_text)
        """)
        counts = ranking.describe(db, 4)
    assert counts["tied_at_cutoff"] == 4
    assert counts["selected_readable"] == counts["min_selected_readable"] == 2
    assert counts["max_selected_readable"] == 3


@pytest.fixture
def published(local, tmp_path):
    store, parts, download = local
    storage.transfer_parts(store, tmp_path, parts, download=download)
    archive.commit(store, tmp_path, parts, expected=4)
    mirror_dir = tmp_path / "offline"
    archive.verify(store, mirror_dir)
    return store, mirror_dir, archive.checked_locator(mirror_dir)["parts"]


def test_resumable_compressed_download_and_local_row_group(published):
    store, folder, parts = published
    one, two = sorted(parts)
    assert mirror.mirror(folder, parts)["missing_files"] == 2
    with pytest.raises(ValueError, match="Missing"):
        mirror.mirror(folder, parts, verify=True)
    with pytest.raises(ValueError, match="Missing compressed"):
        read_local(folder, *locate(folder, "second"))
    store.client.fail = two
    with pytest.raises(OSError, match="connection lost"):
        mirror.mirror(folder, parts, store=store)
    assert not (folder / "papers" / two).exists()
    assert mirror.mirror(folder, parts)["missing_files"] == 1
    with pytest.raises(ValueError, match="Incomplete"):
        search.search(folder, ["words"])
    assert search.search(folder, ["words"], division="cs")["count"] == 2
    store.client.fail = None
    status = mirror.mirror(folder, parts, store=store)
    assert status["downloaded"] == 1 and status["verified"] == 2
    assert status["downloaded_bytes"] == parts[two]["bytes"]
    assert mirror.mirror(folder, parts, store=store)["downloaded_bytes"] == 0
    assert mirror.mirror(folder, parts, verify=True)["verified"] == 2
    assert store.client.downloads.count(storage.PREFIX + "papers/" + one) == 1
    assert len(store.client.downloads) == 3
    text, details = read_local(folder, *locate(folder, "second"))
    assert text == "Some invented words for second" and details == {
        "bytes_fetched": 0,
        "requests": 0,
    }
    assert not (folder / "cache").exists()


def test_changed_copy_and_low_space_fail_before_new_downloads(published, monkeypatch):
    store, folder, parts = published
    with monkeypatch.context() as m:
        m.setattr(mirror.shutil, "disk_usage", lambda _: SimpleNamespace(free=0))
        with pytest.raises(OSError, match="space"):
            mirror.mirror(folder, parts, store=store)
    with pytest.raises(ValueError, match="rate"):
        mirror.mirror(folder, parts, store=store, rate=0)
    assert not store.client.downloads
    one, two = sorted(parts)
    paths = mirror.plan(folder, parts)
    first = paths[one]
    first.parent.mkdir(parents=True, exist_ok=True)
    first.write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Conflicting"):
        mirror.mirror(folder, parts, store=store)
    first.write_bytes(b"x" * parts[one]["bytes"])
    with pytest.raises(ValueError, match="Checksum"):
        mirror.mirror(folder, parts, store=store)
    assert not store.client.downloads and not paths[two].exists()
    first.unlink()
    first.symlink_to(folder / "locator.parquet")
    with pytest.raises(ValueError, match="link"):
        mirror.mirror(folder, parts, store=store)


def test_cannot_install_damaged_download(published):
    store, folder, parts = published
    key = storage.PREFIX + "papers/" + sorted(parts)[0]
    data, meta = store.client.data[key]
    store.client.data[key] = (data[::-1], meta)
    with pytest.raises(ValueError, match="Checksum"):
        mirror.mirror(folder, parts, store=store)
    assert mirror.mirror(folder, parts)["missing_files"] == 2
    assert not list((folder / "papers").rglob("*.parquet"))


def test_offline_views_search_and_reuse(published, monkeypatch):
    store, folder, parts = published
    mirror.mirror(folder, parts, store=store)
    report = search.build(folder)
    assert report["papers"] == 4 and report["files"] == 2
    with duckdb.connect(report["database"], read_only=True) as db:
        assert db.sql("select count(*) from papers").fetchall() == [(4,)]
        assert db.sql("select count(*) from locations").fetchall() == [(4,)]
        assert db.sql("select papers from snapshot").fetchall() == [(4,)]
        assert db.sql("""
            SELECT table_name FROM information_schema.tables
            WHERE table_type='BASE TABLE' AND table_schema='main'
        """).fetchall() == [("snapshot",)]
    with pytest.raises(FileExistsError):
        search.build(folder)
    result = search.search(folder, ["sEcond", "wordS"], year=2020)
    assert not result["cache_hit"] and result["count"] == 1
    assert result["hits"] == [
        {"arxiv_id": "second", "year": 2020, "title": "An invented title for second"}
    ]
    assert pq.read_schema(result["ids"]).names == ["arxiv_id"]
    with monkeypatch.context() as m:

        def no_scan(*args, **kwargs):
            pytest.fail("a cache hit should bypass the full text scan")

        m.setattr(search.duckdb.DuckDBPyConnection, "sql", no_scan)
        hit = search.search(folder, ["WORDS", "second", "wordS"], year=2020, limit=0)
    assert hit["cache_hit"] and hit["ids"] == result["ids"] and not hit["hits"]
    uncached = search.search(folder, ["sEcond", "wordS"], year=2020, cache=False)
    assert uncached["hits"] == result["hits"] and uncached["ids"] is None
    assert search.search(folder, ["sEcond"], division="math")["count"] == 1
    assert search.search(folder, ["sEcond"])["count"] == 2
    assert search.search(folder, ["An invented title"])["count"] == 0
    for phrase in ["%", "_", ".*", "' or 1=1 --"]:
        assert search.search(folder, [phrase], cache=False)["count"] == 0
    for q in ([], ["  "]):
        with pytest.raises(ValueError, match="nonempty"):
            search.search(folder, q)
    with pytest.raises(ValueError, match="No papers"):
        search.search(folder, ["words"], division="unknown")
    with pytest.raises(ValueError, match="selection"):
        search.load_hits(result["ids"], "wrong")


def test_cache_cannot_hide_missing_local_file(published):
    store, folder, parts = published
    mirror.mirror(folder, parts, store=store)
    terms = ["nonexistent"]
    assert search.search(folder, terms)["count"] == 0
    assert search.search(folder, terms)["cache_hit"]
    (folder / "papers" / sorted(parts)[0]).unlink()
    with pytest.raises(ValueError, match="Incomplete"):
        search.search(folder, terms)


def test_citation_sort_uses_the_same_ids(published, monkeypatch):
    store, folder, parts = published
    mirror.mirror(folder, parts, store=store)
    unranked = search.search(folder, ["sEcOnD"])
    assert unranked["count"] == 2
    file = folder.parent / ranking.COUNTS
    pq.write_table(
        pa.table({"arxiv_id": ["first", "last", "second"], "citation_count": [300, 2, 9]}), file
    )

    def check(path):
        assert path == file

    monkeypatch.setattr(ranking, "check_counts", check)
    ranked = search.search(folder, ["second"], cited=True)
    assert ranked["cache_hit"] and unranked["ids"] == ranked["ids"]
    assert [p["citation_count"] for p in ranked["hits"]] == [9, 2]
    assert ranked["hits"][0]["arxiv_id"] == "second"
    assert search.search(folder, ["Second heading"], cited=True)["hits"][0]["arxiv_id"] == "last"


def test_reader_uses_local_disk_before_connecting(published, monkeypatch, capsys):
    store, folder, parts = published

    def unexpected(_self):
        pytest.fail("the reader must not open a cloud connection")

    monkeypatch.setattr(R2, "__init__", unexpected)
    args = ["text_reader.py", "second", "--folder", str(folder), "--cache"]
    monkeypatch.setattr(sys, "argv", args + ["--offline"])
    with pytest.raises(SystemExit) as err:
        reader.main()
    assert err.value.code == 2 and "Missing compressed file" in capsys.readouterr().err
    mirror.mirror(folder, parts, store=store)
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", args)
    reader.main()
    record = json.loads(capsys.readouterr().out)
    assert record["arxiv_id"] == "second" and record["requests"] == record["bytes_fetched"] == 0
    assert (folder / "cache/arxiv-second/paper.md").read_text() == "Some invented words for second"
