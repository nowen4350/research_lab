"""Synthetic Cornell records and a memory-only R2 client. No accounts or network."""

import base64
import hashlib
import io
import json
from dataclasses import replace
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from arxiv_catalog import build, check
from arxiv_r2 import inventory, publish, restore_catalog
from arxiv_source import MEMBER, Release, digest, fetch, verify
from botocore.exceptions import ClientError
from warehouse.storage import R2


def paper(i, categories):
    return {
        "id": i,
        "authors": "Editor, A",
        "title": "An invented\n example",
        "categories": categories,
        "abstract": "A demonstration.",
        "versions": [
            {"version": "v1", "created": "Sun, 9 Jun 2019 13:21:02 GMT"},
            {"version": "v2", "created": "Fri, 28 Feb 2020 09:30:24 GMT"},
        ],
        "update_date": "2020-03-01",
        "doi": None,
        "journal-ref": None,
        "license": None,
    }


def source(folder, rows):
    path = folder / "arxiv-1.zip"
    data = b"".join((json.dumps(r) + "\n").encode() for r in rows)
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as f:
        f.writestr(MEMBER, data)
    return path, Release(1, path.stat().st_size, digest(path, "md5"), len(data))


def test_release_identity_and_resume(tmp_path):
    path, release = source(tmp_path, [paper("1", "math.LO cs.AI")])
    destination = tmp_path / "download"
    destination.mkdir()
    data = path.read_bytes()
    (destination / "arxiv-1.zip.part").write_bytes(data[:20])

    class Response(io.BytesIO):
        status = 206

        def getheader(self, name):
            return {
                "Content-Length": str(len(data) - 20),
                "Content-Range": f"bytes 20-{len(data) - 1}/{len(data)}",
            }[name]

    def download(request, timeout):
        assert request.headers["Range"] == "bytes=20-"
        return Response(data[20:])

    target = fetch(destination, release, download)
    assert target.read_bytes() == data
    assert fetch(destination, release, None) == target
    with pytest.raises(ValueError, match="digest"):
        verify(path, replace(release, md5="0" * 32))
    with pytest.raises(ValueError, match="exactly"):
        verify(path, replace(release, expanded=0))


def test_invalid_or_repeated_records_never_publish(tmp_path):
    original = paper("abc", "cs.AI")
    dest = tmp_path / "catalog-1"
    for bad in ([], [original, original], [{**original, "versions": []}]):
        path, release = source(tmp_path, bad)
        with pytest.raises(ValueError):
            build(path, dest, release)
        assert not dest.exists()


@pytest.fixture
def catalog(tmp_path):
    papers = [paper("id1", "math.LO cs.LO"), paper("id2", "cs.AI"), paper("old/99", "hep-ph")]
    src, release = source(tmp_path, papers)
    folder = tmp_path / "catalog-1"
    result = build(src, folder, release)
    assert result["summary"]["papers"] == 3
    assert result["rows"] == {"cs": 1, "math": 1, "other": 1}
    assert result["summary"]["first_submission"] == "2019-06-09"
    assert check(folder, release) == result
    return folder, release


def test_tamper_fails(catalog):
    folder, release = catalog
    with pytest.raises(FileExistsError):
        build(folder.parent / "arxiv-1.zip", folder, release)
    (folder / "cs.parquet").write_bytes(b"truncated")
    with pytest.raises(ValueError, match="differs"):
        inventory(folder.parent, release)


class Bucket:
    def __init__(self):
        self.data = {}
        self.rules = []
        self.fail = None

    def get_bucket_lifecycle_configuration(self, **_kwargs):
        return {"Rules": self.rules}

    def head_object(self, *, Key, **_kwargs):
        if Key not in self.data:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")
        data, metadata = self.data[Key]
        return {
            "ETag": hashlib.md5(data).hexdigest(),
            "Metadata": metadata,
            "ContentLength": len(data),
        }

    def put_object(self, *, Key, Body, ContentMD5, IfNoneMatch, Metadata, **_kwargs):
        assert IfNoneMatch == "*" and Key not in self.data
        if self.fail and Key.endswith(self.fail):
            raise OSError("Simulated interruption")
        raw = Body.read()
        assert base64.b64decode(ContentMD5) == hashlib.md5(raw).digest()
        self.data[Key] = (raw, Metadata)

    def get_object(self, *, Key, **_kwargs):
        if self.fail and Key.endswith(self.fail):
            raise OSError("Simulated read interruption")
        return {"Body": io.BytesIO(self.data[Key][0])}


def test_no_expiration_no_overwrite_manifest_last(catalog):
    folder, release = catalog
    files = inventory(folder.parent, release)
    store = object.__new__(R2)
    store.bucket = "fixture"
    bucket = store.client = Bucket()
    bucket.rules = [
        {"Status": "Enabled", "Filter": {"Prefix": "arxiv/"}, "Expiration": {"Days": 1}}
    ]
    with pytest.raises(ValueError, match="expiration"):
        publish(store, files, 1)
    assert not bucket.data
    bucket.rules = []
    bucket.fail = "cs.parquet"
    with pytest.raises(OSError, match="interruption"):
        publish(store, files, 1)
    assert len(bucket.data) == 1 and not any("manifest" in k for k in bucket.data)
    bucket.fail = None
    assert publish(store, files, 1)["created"] == 4
    assert list(bucket.data)[-1] == "arxiv/v1/kaggle-1/manifest.json"
    assert publish(store, files, 1, check_only=True)["created"] == 0
    assert publish(store, files, 1)["created"] == 0
    bucket.data[next(iter(bucket.data))] = b"different", {}
    with pytest.raises(ValueError, match="differs"):
        publish(store, files, 1)


def test_restore_only_parquet_and_resume(catalog):
    folder, release = catalog
    store = object.__new__(R2)
    store.bucket = "fixture"
    bucket = store.client = Bucket()
    publish(store, inventory(folder.parent, release), 1)
    reference = (folder / "manifest.json").read_bytes()
    root = folder.parent / "restore"
    bucket.fail = "math.parquet"
    with pytest.raises(OSError, match="interruption"):
        restore_catalog(store, root, reference, release)
    assert not (root / "catalog-1").exists()
    assert (root / ".catalog-1.incomplete/cs.parquet").is_file()
    bucket.fail = "cs.parquet"  # Must reuse it, without another request.
    result = restore_catalog(store, root, reference, release)
    assert result["downloaded"] == 2 and result["papers"] == 3
    assert check(root / "catalog-1", release) == json.loads(reference)
    assert not list(root.rglob("*.zip"))
    assert restore_catalog(store, root, reference, release)["downloaded"] == 0


def test_restore_rejects_wrong_release_and_corrupted_response(catalog):
    folder, release = catalog
    store = object.__new__(R2)
    store.bucket = "fixture"
    bucket = store.client = Bucket()
    publish(store, inventory(folder.parent, release), 1)
    reference = (folder / "manifest.json").read_bytes()
    root = folder.parent / "restore"
    with pytest.raises(ValueError, match="Remote manifest"):
        restore_catalog(store, root, reference + b" ", release)
    assert not root.exists()
    bucket.data["arxiv/v1/kaggle-1/cs.parquet"] = b"truncated", {}
    with pytest.raises(ValueError, match="checksum"):
        restore_catalog(store, root, reference, release)
    assert not list(root.rglob("*.parquet"))
    f = root / ".catalog-1.incomplete/cs.parquet"
    f.write_bytes(b"local copy")
    with pytest.raises(ValueError, match="Local part conflict"):
        restore_catalog(store, root, reference, release)
    assert f.read_bytes() == b"local copy"


def test_ambiguous_publication_links_remain_distinct(tmp_path):
    import duckdb
    from bridge import pairs, summarize

    with duckdb.connect() as db:
        db.execute("""
            CREATE TABLE snapshot AS SELECT 'demo' AS id;
            CREATE TABLE articles(pmid BIGINT, doi VARCHAR);
            INSERT INTO articles VALUES (1,' 10.1234/foo '), (2,'10.1234/bar'),
                (3,'10.1234/bar'), (4,NULL), (5,'10.1234/x 10.1234/y');
            CREATE TABLE preprints(arxiv_id VARCHAR, doi VARCHAR);
            INSERT INTO preprints VALUES ('a','10.1234/FOO'), ('b','10.1234/foo'),
                ('c','10.1234/bar'),('d','10.1234/x 10.1234/y'), ('e','10.1234/extra')
        """)
        result = summarize(db)
        assert result["shared_dois"] == 2
        assert result["one_to_one"] == 0
        assert result["multiple_preprints"] == result["multiple_pubmed"] == 1
        assert result["candidate_pairs"] == 4
        assert result["usable_arxiv_rows"] == 4
        result["arxiv_version"] = 1
        file = tmp_path / "links.parquet"
        with file.open("xb") as out:
            pairs(db, result, out)
        data = db.read_parquet(str(file))
        assert data.filter("article='pmid:1'").count("*").fetchall() == [(2,)]


def test_title_signals_and_full_pair_coverage():
    import duckdb
    from bridge import summarize, title_counts, title_signal

    assert title_signal("Ａ weighted study.", "a WEIGHTED study") == "same_tokens"
    assert title_signal("café economics", "Cafe\u0301 health") == "some_shared"
    assert title_signal("A B", "C D") == "too_few_tokens"
    assert title_signal(None, "Long missing title") == "too_few_tokens"
    assert title_signal("Graph methods", "Animal locomotion") == "disjoint"
    with duckdb.connect() as db:
        db.execute("""
            CREATE TABLE snapshot AS SELECT 'demo' AS id;
            CREATE TABLE articles(pmid BIGINT, doi VARCHAR, title VARCHAR);
            INSERT INTO articles VALUES (1,'10.1010/a','ALPHA bravo'),
                (2,'10.1010/b','Long title'), (3,'10.1010/b','Unrelated notice');
            CREATE TABLE preprints(arxiv_id VARCHAR, doi VARCHAR, title VARCHAR);
            INSERT INTO preprints VALUES ('p','10.1010/a','Alpha, bravo.'),
                ('q','10.1010/b','Longer title');
        """)
        totals = summarize(db)
        assert title_counts(db, totals["candidate_pairs"]) == {
            "one_to_one": {"same_tokens": 1},
            "ambiguous": {"some_shared": 1, "disjoint": 1},
        }
        with pytest.raises(ValueError, match="coverage"):
            title_counts(db, 4)
        with pytest.raises(ValueError, match="No pairs"):
            title_counts(db, 0)
