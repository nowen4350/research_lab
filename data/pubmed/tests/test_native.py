import hashlib
import io
import sys
from unittest.mock import Mock

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from warehouse import __main__ as cli
from warehouse import catalog, intervals, native, snapshot, storage
from warehouse.records import SCHEMA, STRIDE

TEXT = "Prospective cohort adjusted odds ratio 1.22, 95% CI 1.02-1.05."


def article(pmid, refs=(), **kw):
    return (
        dict(
            pmid=pmid,
            title=f"Study {pmid}",
            year=2014,
            abstract=TEXT,
            journal="Journal",
            authors=[dict(last_name=f"Name {pmid}", affiliations=["West"])],
            publication_types=["Journal Article"],
            reference_pmids=list(refs),
            deleted=False,
        )
        | kw
    )


def add(root, rows, old=None, *, delta=True):
    parts = old["parts"][:] if old else []
    sources = old["sources"][:] if old else []
    n = len(parts) + 1
    rows = [r | dict(event_id=n * STRIDE + i) for i, r in enumerate(rows, 1)]
    buf = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), buf)
    data = buf.getvalue()
    sha = hashlib.sha256(data).hexdigest()
    path = f"parts/{sha}.parquet"
    (root / "parts").mkdir(parents=True, exist_ok=True)
    (root / path).write_bytes(data)
    parts.append(
        dict(
            path=path,
            sha256=sha,
            rows=len(rows),
            first=n,
            last=n,
            size=len(data),
            delta=n > 1 and delta,
        )
    )
    section = "updatefiles" if n > 1 and delta else "baseline"
    sources.append(dict(section=section, name=f"pubmed26n{n:04d}.xml.gz", md5="0" * 32, size=100))
    with snapshot.connect(None) as db:
        snapshot.views(db, f"{root}/", parts)
        stats = snapshot.summary(db)
    return dict(sources=sources, parts=parts, scope="full", stats=stats, recipe="test")


def bucket(root):
    store = Mock()
    store.exists.return_value = False

    def fetch(Bucket, Key):
        assert Bucket == store.bucket and Key.startswith(storage.PREFIX)
        return {"Body": io.BytesIO((root / Key.removeprefix(storage.PREFIX)).read_bytes())}

    store.client.get_object.side_effect = fetch
    return store


def test_sync_without_local_parquet(tmp_path, monkeypatch, capsys):
    src, root = tmp_path / "r2", tmp_path / "host"
    store = bucket(src)
    m = add(src, [article(1), article(2, [1, 1, 2])])
    native.sync(root, m, store)
    assert store.client.get_object.call_count == 1
    assert not list(root.rglob("*.parquet"))
    with native.open_local(root, "full") as db:
        assert native.identity(db) == m
        assert db.sql("""SELECT current_setting('access_mode'),
                          current_setting('enable_external_access'),
                          current_setting('temp_directory')""").fetchall() == [
            ("read_only", False, "")
        ]
        assert db.sql("SELECT count(*) FROM authors").fetchall() == [(2,)]
        assert db.sql("SELECT pmid,citing_pmids FROM studies ORDER BY pmid").fetchall() == [
            (1, 1),
            (2, 0),
        ]
        with pytest.raises(duckdb.Error):
            db.execute("DELETE FROM articles")
        with pytest.raises(duckdb.Error):
            db.sql("FROM read_parquet('not-opened.parquet')").fetchall()

    file = native.path(root, "full")
    timestamp = file.stat().st_mtime_ns
    store.reset_mock()
    native.sync(root, m, store)
    assert file.stat().st_mtime_ns == timestamp
    assert not store.mock_calls
    monkeypatch.setattr(cli, "R2", Mock(side_effect=AssertionError("unexpected network")))
    for args in (["query", "select count(*) from articles"], ["status"], ["verify"]):
        monkeypatch.setattr(sys, "argv", ["warehouse", "--root", str(root), *args, "--native"])
        cli.main()
    assert "offline" in capsys.readouterr().err
    monkeypatch.setattr(
        sys, "argv", ["warehouse", "--root", str(root), "query", "--native", "select 1; select 2"]
    )
    with pytest.raises(SystemExit, match="single SELECT"):
        cli.main()


def test_revision_and_delete_across_multiple_remote_deltas(tmp_path, capsys):
    src, root = tmp_path / "r2", tmp_path / "host"
    store = bucket(src)
    m = add(src, [article(1), article(2, [1, 1]), article(3, [1, 4])])
    n = add(src, [article(1, deleted=True), article(2, [3]), article(4, [3])], m)
    final = add(src, [article(2, [4], abstract=None), article(5, [4, 4])], n)
    native.sync(root, m, store)
    with snapshot.connect(None, native.path(root, "full")) as db:
        intervals.materialize(db)
        intervals.materialize(db)
        assert "Reusing 3 pairs" in capsys.readouterr().out
    store.reset_mock()
    native.sync(root, final, store)
    assert store.client.get_object.call_count == 2
    with native.open_local(root, "full") as db:
        assert snapshot.summary(db) == final["stats"]
        assert db.sql("SELECT pmid FROM affiliations ORDER BY pmid").fetchall() == [
            (2,),
            (3,),
            (4,),
            (5,),
        ]
        assert db.sql("SELECT pmid,citing_pmids FROM studies ORDER BY pmid").fetchall() == [
            (3, 1),
            (4, 3),
            (5, 0),
        ]
        assert ("reported_intervals",) not in db.sql("SHOW TABLES").fetchall()
    with pytest.raises(ValueError, match="history diverged"):
        native.sync(root, n, store)


def test_bad_delta_preserves_previous_snapshot_and_analysis(tmp_path):
    m = add(tmp_path, [article(10)])
    n = add(tmp_path, [article(10, deleted=True), article(12)], m)
    native.sync(tmp_path, m)
    with snapshot.connect(None, native.path(tmp_path, "full")) as db:
        intervals.materialize(db)
    broken = n | {"stats": m["stats"]}
    with pytest.raises(ValueError, match="disagree"):
        native.sync(tmp_path, broken)
    with native.open_local(tmp_path, "full") as db:
        assert native.identity(db) == m
        assert db.sql("SELECT pmid FROM reported_intervals").fetchall() == [(10,)]
        assert db.sql("SELECT pmid FROM articles").fetchall() == [(10,)]
    native.sync(tmp_path, n)


def test_resumes_without_rereading_checked_group(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "GROUP", 1)
    src, root = tmp_path / "r2", tmp_path / "host"
    m = add(src, [article(1)])
    n = add(src, [article(2, [1])], m, delta=False)
    store = bucket(src)
    fetch = store.client.get_object.side_effect
    store.client.get_object.side_effect = [
        {"Body": io.BytesIO((src / m["parts"][0]["path"]).read_bytes())},
        {"Body": io.BytesIO(b"corrupt")},
    ]
    with pytest.raises(ValueError, match="Corrupt"):
        native.sync(root, n, store)
    assert not native.path(root, "full").exists()
    store.client.get_object.side_effect = fetch
    native.sync(root, n, store)
    assert store.client.get_object.call_count == 3
    with native.open_local(root, "full") as db:
        assert snapshot.summary(db) == n["stats"]


def test_study_cache_integrity_and_local_preference(tmp_path):
    m = add(tmp_path, [article(1)])
    store = Mock()
    store.exists.return_value = True
    data = b"broken"
    store.client.get_object.return_value = dict(
        Body=io.BytesIO(data),
        ContentLength=len(data),
        Metadata={"sha256": "wrong", "pubmed-snapshot": snapshot.name(m)},
    )
    with pytest.raises(ValueError, match="integrity"):
        native.sync(tmp_path, m, store)
    store.client.get_object.assert_called_once_with(
        Bucket=store.bucket, Key=storage.PREFIX + catalog.study_path(snapshot.name(m))
    )
    assert not native.path(tmp_path, "full").exists()
    native.sync(tmp_path, m)
    with native.open_local(tmp_path, "full") as db:
        assert db.sql("SELECT remote_bytes FROM load_state").fetchall() == [(0,)]


def test_bad_or_missing_local_input_fails_closed(tmp_path):
    m = add(tmp_path, [article(1)])
    (tmp_path / m["parts"][0]["path"]).write_bytes(b"broken")
    store = Mock()
    with pytest.raises(ValueError, match="Invalid part"):
        native.sync(tmp_path, m, store)
    assert not store.mock_calls
    with pytest.raises(ValueError, match="Missing local part"):
        native.sync(tmp_path / "other", m)
    with pytest.raises(ValueError, match="sync first"):
        native.open_local(tmp_path, "full")


def test_cache_is_scoped_to_snapshot_and_recipe(monkeypatch):
    key = "demo"
    saved = catalog.study_path(key)
    assert saved != catalog.study_path("other")
    monkeypatch.setattr(catalog.duckdb, "__version__", "different")
    assert catalog.study_path(key) != saved


def test_local_update_history_matches_independent_citing_sets(tmp_path):
    import random

    rng = random.Random(931)
    live = {1: [2, 2], 2: []}
    m = add(tmp_path, [article(k, refs) for k, refs in live.items()])
    native.sync(tmp_path, m)
    for _ in range(8):
        changes = []
        for pmid in rng.sample(range(2, 14), 5):
            refs = rng.choices(range(1, 14), k=5)
            if rng.random() < 0.22:
                changes.append(article(pmid, deleted=True))
                live.pop(pmid, None)
            else:
                match = rng.random() < 0.65
                changes.append(article(pmid, refs, abstract=TEXT if match else None))
                live[pmid] = refs
        m = add(tmp_path, changes, m)
        native.sync(tmp_path, m)
        with native.open_local(tmp_path, "full") as db:
            assert snapshot.summary(db) == m["stats"]
            hits = db.sql("select pmid from articles where abstract is not null").fetchall()
            expected = {
                k: sum(k in refs and k != citing for citing, refs in live.items()) for (k,) in hits
            }
            assert dict(db.sql("select pmid,citing_pmids from studies").fetchall()) == expected


def test_catalog_with_changed_schema_is_never_reused(monkeypatch):
    store = Mock(base="r2://lab-example/pubmed/v1/")
    key = "demo"
    existing = catalog.catalog_path(key, True)
    store.exists.side_effect = lambda value: value == existing
    attach = Mock()
    monkeypatch.setattr(catalog, "attach", attach)
    with snapshot.connect(None) as db:
        assert catalog.open_latest(db, store, key, True)
        attach.assert_called_once_with(db, store.base + existing, key, True)
        monkeypatch.setattr(catalog, "SCHEMA", 2)
        assert not catalog.open_latest(db, store, key)


def test_cli_sync_and_derived_cache_never_need_bucket_offline(tmp_path, monkeypatch, capsys):
    from warehouse.acquire import atomic, encode

    m = add(tmp_path, [article(123)])
    key = snapshot.name(m)
    atomic(tmp_path / "snapshots" / (key + ".json"), encode(m))
    atomic(tmp_path / "full.current", (key + "\n").encode())
    monkeypatch.setattr(cli, "R2", Mock(side_effect=AssertionError("offline")))

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["warehouse", "--root", str(tmp_path), *args])
        cli.main()

    run("sync", "--offline")
    run("derive")
    file = native.path(tmp_path, "full")
    checked = file.stat().st_mtime_ns
    run("sync", "--offline")
    run("derive")
    assert checked == file.stat().st_mtime_ns
    assert "Reusing 1 pairs" in capsys.readouterr().out
    with native.open_local(tmp_path, "full") as db:
        assert db.sql("SELECT signal FROM reported_intervals").fetchall() == [("outside interval",)]
    monkeypatch.setattr(intervals, "hash_file", lambda _: "changed")
    run("derive")
    assert "Materialized 1 pairs" in capsys.readouterr().out


def test_remote_sync_uses_pinned_manifest(tmp_path, monkeypatch):
    src, root = tmp_path / "r2", tmp_path / "host"
    store = bucket(src)
    m = add(src, [article(41)])
    key = snapshot.name(m)
    store.manifest.return_value = m
    monkeypatch.setattr(cli, "R2", lambda: store)
    monkeypatch.setattr(sys, "argv", ["warehouse", "--root", str(root), "sync", "--snapshot", key])
    cli.main()
    store.manifest.assert_called_once_with(key)
    store.latest.assert_not_called()
    with native.open_local(root, "full") as db:
        assert native.identity(db) == m


def test_split_validation_preserves_fingerprint_and_rejects_duplicates():
    with snapshot.connect(None) as db:
        db.execute("""CREATE TABLE articles AS SELECT i AS pmid, 2*i AS event_id,
            CASE WHEN i % 3 = 0 THEN 'text' END AS abstract,
            (i % 13)::VARCHAR AS journal FROM range(1, 10002) t(i)""")
        exact = snapshot.summary(db)
        assert snapshot.summary(db, native=True) == exact
        assert (exact["articles"], exact["abstracts"], exact["journals"]) == (10001, 3333, 13)
        db.execute("INSERT INTO articles FROM articles WHERE pmid = 1")
        with pytest.raises(ValueError, match="10002 records for 10001 PMIDs"):
            snapshot.summary(db, native=True)
