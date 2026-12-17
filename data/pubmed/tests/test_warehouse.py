import gzip
import hashlib
import io
import json
import random
from pathlib import Path
from unittest.mock import Mock

import duckdb
import pytest
from warehouse import acquire, snapshot, stage, storage
from warehouse.records import STRIDE, events


def article(pmid, label="Example", author="Lee", ref=81):
    return f"""<PubmedArticle><MedlineCitation>
    <PMID Version="2">{pmid}</PMID><Article>
      <Journal><JournalIssue><PubDate><MedlineDate>1999 Dec-2000 Jan</MedlineDate>
      </PubDate></JournalIssue><Title>Journal</Title></Journal>
      <ArticleTitle>{label} <i>text</i> &amp; <sup>2</sup>.</ArticleTitle>
      <Abstract><AbstractText Label="A">one &amp; two</AbstractText>
      <AbstractText>three</AbstractText></Abstract>
      <ELocationID EIdType="doi">10.000/test</ELocationID>
      <AuthorList><Author><LastName>{author}</LastName>
      <AffiliationInfo><Affiliation>Example U.</Affiliation></AffiliationInfo>
      <Identifier Source="ORCID">orcid</Identifier></Author>
      <Author><CollectiveName>Test Group</CollectiveName></Author></AuthorList>
      <Language>eng</Language><PublicationTypeList><PublicationType>Paper</PublicationType>
      </PublicationTypeList>
    </Article><MeshHeadingList><MeshHeading>
    <DescriptorName MajorTopicYN="Y" UI="D1">Term</DescriptorName>
    <QualifierName>Q</QualifierName></MeshHeading></MeshHeadingList>
    </MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="pmc">PMC1</ArticleId>
    </ArticleIdList><ReferenceList><ReferenceList><Reference><ArticleIdList>
    <ArticleId IdType="pubmed">{ref}</ArticleId></ArticleIdList></Reference>
    </ReferenceList></ReferenceList></PubmedData></PubmedArticle>"""


def delete(*ids):
    body = "".join(f"<PMID>{p}</PMID>" for p in ids)
    return f"<DeleteCitation>{body}</DeleteCitation>"


def xml(body):
    return f"<PubmedArticleSet>{body}</PubmedArticleSet>".encode()


def raw(root, i, body):
    file = acquire.Source("baseline" if i == 1 else "updatefiles", f"pubmed26n{i:04d}.xml.gz")
    path = root / "raw" / file.path
    path.parent.mkdir(parents=True, exist_ok=True)
    data = gzip.compress(xml(body), mtime=0)
    path.write_bytes(data)
    return dict(
        name=file.name, section=file.section, md5=hashlib.md5(data).hexdigest(), size=len(data)
    )


def build(root, rows):
    acquire.atomic(root / "full-sources.json", acquire.encode(rows))
    return snapshot.build(root, "full", workers=1)


def test_parser():
    a, b, c = events(io.BytesIO(xml(article(1) + delete(2, 3))), 4)
    assert a["pmid"] == 1
    assert a["version"] == 2 and a["year"] == 1999
    assert a["doi"] == "10.000/test" and a["pmc"] == "PMC1"
    assert a["title"] == "Example text & 2."
    assert a["abstract"] == "A: one & two\nthree"
    assert a["mesh"] == [("D1", "Term", True, ["Q"])]
    assert a["reference_pmids"] == [81]
    assert b == dict(pmid=2, deleted=True, event_id=4 * STRIDE + 2)
    assert c == dict(pmid=3, deleted=True, event_id=4 * STRIDE + 3)


def test_book():
    body = """<PubmedBookArticle><BookDocument><PMID>92</PMID>
    <ArticleIdList><ArticleId IdType="doi">10.book/1</ArticleId></ArticleIdList>
    <Book><BookTitle>Book</BookTitle><PubDate><Year>2020</Year></PubDate></Book>
    <AuthorList Type="editors"><Author><LastName>Editor</LastName></Author></AuthorList>
    </BookDocument></PubmedBookArticle>"""
    (a,) = events(io.BytesIO(xml(body)), 1)
    assert (a["kind"], a["year"], a["title"], a["authors"]) == ("book", 2020, "Book", [])
    assert a["doi"] == "10.book/1"


@pytest.mark.parametrize(
    "bad", [b"<unknown/>", xml(""), xml("<Other/>"), xml(delete()), xml(article(-1))]
)
def test_parser_fails_closed(bad):
    with pytest.raises(ValueError):
        list(events(io.BytesIO(bad), 1))


def links(*ids, epoch="26"):
    return "".join(f'<a href="pubmed{epoch}n{i:04d}.xml.gz{s}">' for i in ids for s in ("", ".md5"))


def test_sequence():
    files = acquire.sequence(links(2, 1), links(4, 3))
    assert [f.number for f in files] == [1, 2, 3, 4]
    for bad in (links(4), links(3, 3), links(3, epoch="27"), "", links(3).split("<a href")[1]):
        with pytest.raises(ValueError):
            acquire.sequence(links(1, 2), bad)


class Response(io.BytesIO):
    status = 200


def test_download_corruption_and_resume(tmp_path, monkeypatch):
    client = acquire.NLM()
    f = acquire.Source("baseline", "pubmed26n0001.xml.gz")
    data = b"verified"
    sidecar = f"MD5({f.name})= {hashlib.md5(data).hexdigest()}\n".encode()
    monkeypatch.setattr(acquire.time, "sleep", lambda _: None)
    client.conn = Mock()
    client.conn.getresponse.side_effect = [Response(x) for x in [sidecar, b"truncated", data, data]]
    row, cached = client.fetch(tmp_path, f)
    assert not cached and row["size"] == len(data)
    assert client.fetch(tmp_path, f) == (row, True)
    path = tmp_path / "raw" / f.path
    path.write_bytes(b"damaged!")
    assert client.fetch(tmp_path, f) == (row, False)
    assert path.read_bytes() == data
    assert client.conn.getresponse.call_count == 4
    with pytest.raises(ValueError):
        acquire.checksum(f, sidecar.replace(b"0001", b"0002"))


def test_source_cache(tmp_path):
    row = raw(tmp_path, 1, article(1))
    a = stage.stage_one(tmp_path, row)
    b = stage.stage_one(tmp_path, row)
    assert a.key == b.key and b.cached and not a.cached
    changed = raw(tmp_path, 1, article(2))
    c = stage.stage_one(tmp_path, changed)
    assert not c.cached and c.key != a.key
    Path(c.output).write_bytes(b"oops")
    with pytest.raises(ValueError, match="Bad cache"):
        stage.stage_one(tmp_path, changed)


def test_updates_remove_old_children(tmp_path):
    rows = [raw(tmp_path, 1, article(1) + article(2))]
    m1 = build(tmp_path, rows)
    assert build(tmp_path, rows) == m1
    rows.append(raw(tmp_path, 2, article(1, "New", "Tang", 90) + article(3) + delete(2)))
    m2 = build(tmp_path, rows)
    assert m2["parent"] == snapshot.name(m1)
    assert m1["parts"] == m2["parts"][:1] and m2["parts"][-1]["delta"]
    with duckdb.connect(str(tmp_path / "full.duckdb"), read_only=True) as db:
        assert db.execute("select pmid, cited_pmid from citations order by 1").fetchall() == [
            (1, 90),
            (3, 81),
        ]
        assert db.execute(
            "select last_name,orcid from authors where pmid=1 and position=1"
        ).fetchall()[0] == ("Tang", "orcid")
        assert db.execute("select count(*) from affiliations").fetchall()[0] == (2,)
        assert db.execute("select count(*) from mesh").fetchall()[0] == (2,)
        assert db.execute("select count(*) from publication_types").fetchall()[0] == (2,)
        assert db.execute("select count(*) from abstracts").fetchall()[0] == (2,)
    rows.append(raw(tmp_path, 3, delete(1, 3, 44) + article(2, "Return")))
    m3 = build(tmp_path, rows)
    assert m3["stats"]["articles"] == 1
    with pytest.raises(ValueError, match="Source history changed"):
        build(tmp_path, rows[:-1])
    assert snapshot.current(tmp_path, "full") == m3


def test_generated_history_matches_reference_map(tmp_path, monkeypatch):
    monkeypatch.setattr(snapshot, "PART_FILES", 2)
    rng = random.Random(123)
    expected = {}
    rows = []
    for i in range(1, 9):
        body = ""
        for pos in range(40):
            pmid = rng.randrange(1, 65)
            if i > 1 and rng.random() < 0.3:
                body += delete(pmid)
                expected.pop(pmid, None)
            else:
                body += article(pmid, label=f"{i}-{pos}")
                expected[pmid] = i * STRIDE + pos + 1
        rows.append(raw(tmp_path, i, body))
        if i in (4, 6, 8):
            build(tmp_path, rows)
            with duckdb.connect(str(tmp_path / "full.duckdb"), read_only=True) as db:
                assert dict(db.execute("select pmid,event_id from articles").fetchall()) == expected
    other = tmp_path / "fresh"
    import shutil

    shutil.copytree(tmp_path / "raw", other / "raw")
    assert build(other, rows)["stats"] == snapshot.current(tmp_path, "full")["stats"]


def test_rejects_partial_history(tmp_path):
    row = raw(tmp_path, 1, article(1))
    with pytest.raises(ValueError, match="No NLM"):
        build(tmp_path, [])
    with pytest.raises(ValueError, match="Sequence"):
        build(tmp_path, [row, raw(tmp_path, 3, delete(1))])
    bad = dict(row, md5="f" * 32)
    with pytest.raises(ValueError, match="checksum mismatch"):
        build(tmp_path, [bad])
    assert snapshot.current(tmp_path, "full") is None


def test_existing_objects_and_limits():
    o = storage.Object("parts/test", 12, "x")
    assert storage.required([o], {o.key: (12, "x")}, 12) == []
    with pytest.raises(ValueError, match="above"):
        storage.required([o], {"pubmed/pilot/z": (1, "y")}, 12)
    with pytest.raises(ValueError, match="overwrite"):
        storage.required([o], {o.key: (12, "y")}, 99)


def test_manifest_last_and_retry(tmp_path, monkeypatch):
    m = build(tmp_path, [raw(tmp_path, 1, article(1))])
    store = Mock()
    sent = {}

    def put(root, obj):
        sent[obj.key] = (obj.size, obj.md5)

    store.inventory.side_effect = lambda: dict(sent)
    store.put.side_effect = put
    store.manifest.return_value = m
    store.latest.return_value = None
    verify = Mock(side_effect=ValueError("failed validation"))
    monkeypatch.setattr(storage, "verify_remote", verify)
    with pytest.raises(ValueError, match="failed validation"):
        storage.publish(tmp_path, "full", store, 1)
    assert len(sent) == 2 and not any("snapshots/" in k for k in sent)
    verify.side_effect = None
    storage.publish(tmp_path, "full", store, 1)
    assert "snapshots/" in list(sent)[-1]
    storage.publish(tmp_path, "full", store, 1)
    assert store.put.call_count == 3


def test_bucket_guard():
    settings = {
        "R2_ACCOUNT_ID": "a" * 32,
        "R2_BUCKET": "lab-example",
        "R2_ACCESS_KEY_ID": "test",
        "R2_SECRET_ACCESS_KEY": "test",
    }
    assert storage.credentials(settings | {"OTHER": "ignore"}) == settings
    for bucket in ("", "a/b", "bad name", "bucket'", "-bucket", "a" * 64):
        with pytest.raises(ValueError, match="R2_BUCKET"):
            storage.credentials(settings | {"R2_BUCKET": bucket})
    with pytest.raises(ValueError, match="R2_ACCOUNT_ID"):
        storage.credentials(settings | {"R2_ACCOUNT_ID": "invalid"})


def test_refresh_fetches_only_new_sources(tmp_path, monkeypatch):
    previous = {"sources": [raw(tmp_path, 1, article(1))]}
    files = [
        snapshot.source(previous["sources"][0]),
        acquire.Source("updatefiles", "pubmed26n0002.xml.gz"),
    ]
    new = raw(tmp_path, 2, article(2))
    client = Mock()
    client.discover.return_value = files
    client.fetch.return_value = (new, False)
    monkeypatch.setattr(acquire, "NLM", lambda: client)
    plan = acquire.fetch(tmp_path, previous=previous)
    client.fetch.assert_called_once_with(tmp_path, files[1])
    assert json.loads(plan.read_bytes()) == [*previous["sources"], new]
    client.discover.return_value = [acquire.Source("baseline", "pubmed27n0001.xml.gz")]
    with pytest.raises(ValueError, match="history changed"):
        acquire.fetch(tmp_path, previous=previous)


def test_compaction_checkpoint_survives_interruption(tmp_path, monkeypatch):
    rows = [raw(tmp_path, 1, article(1) + article(2))]
    with monkeypatch.context() as m:
        m.setattr(snapshot, "install", Mock(side_effect=OSError("power lost")))
        with pytest.raises(OSError, match="power lost"):
            build(tmp_path, rows)
    assert not (tmp_path / "full.current").exists()
    parts = list((tmp_path / "parts").glob("*.parquet"))
    assert len(parts) == 1
    modified = parts[0].stat().st_mtime_ns
    assert build(tmp_path, rows)["stats"]["articles"] == 2
    assert modified == parts[0].stat().st_mtime_ns


def test_restore_from_parquet_and_integrity(tmp_path):
    manifest = build(tmp_path, [raw(tmp_path, 1, article(1))])
    (part,) = manifest["parts"]
    store = storage.R2.__new__(storage.R2)
    store.bucket = "lab-example"
    store.client = Mock()
    store.manifest = Mock(return_value=manifest)
    store.client.get_object.side_effect = [
        {"Body": io.BytesIO(b"bad")},
        {"Body": io.BytesIO((tmp_path / part["path"]).read_bytes())},
    ]
    replica = tmp_path / "replica"
    key = snapshot.name(manifest)
    with pytest.raises(ValueError, match="checksum failed"):
        storage.restore(replica, key, store, 1)
    assert not (replica / part["path"]).exists()
    assert not (replica / "full.current").exists()
    storage.restore(replica, key, store, 1)
    assert not (replica / "raw").exists()
    assert snapshot.current(replica, "full") == manifest
    storage.restore(replica, key, store, 1)
    assert store.client.get_object.call_count == 2


def test_nlm_statistics(tmp_path):
    from warehouse.audit import parse_stats

    file = snapshot.source(raw(tmp_path, 2, article(1) + delete(2)))
    text = """<h4>Filename: pubmed26n0002.xml -- Created: Monday</h4>
        <td align="left">Citation Set Total</td><td align="right">1</td>
        <td align="left">Deletes</td>
        <td align="right">1</td>"""
    assert parse_stats(file, text) == dict(file_number=2, records=1, deletions=1)
    for bad in (text.replace("0002", "0003"), text.replace("Deletes", "")):
        with pytest.raises(ValueError):
            parse_stats(file, bad)


def test_r2_put_is_conditional_and_checks_bytes(tmp_path):
    from botocore.exceptions import ClientError

    row = raw(tmp_path, 1, article(1))
    (obj,) = storage.raw_objects([row])
    store = storage.R2.__new__(storage.R2)
    store.bucket = "lab-example"
    store.client = Mock()
    store.client.head_object.return_value = {"ContentLength": obj.size, "ETag": f'"{obj.md5}"'}
    store.put(tmp_path, obj)
    assert store.client.put_object.call_args.kwargs["IfNoneMatch"] == "*"
    # A concurrent writer has won. Accept only identical content.
    store.client.put_object.side_effect = ClientError(
        {"ResponseMetadata": {"HTTPStatusCode": 412}}, "PutObject"
    )
    store.put(tmp_path, obj)
    store.client.head_object.return_value = {"ContentLength": obj.size, "ETag": "different"}
    with pytest.raises(ValueError, match="verification failed"):
        store.put(tmp_path, obj)


def test_latest_uses_published_manifests_only():
    store = storage.R2.__new__(storage.R2)
    store.bucket = "lab-example"
    store.client = Mock()
    prefix = storage.PREFIX + "snapshots/"
    latest = "full-pubmed26n10000-" + "b" * 16
    pages = store.client.get_paginator.return_value.paginate
    pages.return_value = [
        {"Contents": [{"Key": prefix + "full-pubmed26n9999-" + "a" * 16 + ".json"}]},
        {
            "Contents": [
                {"Key": prefix + latest + ".json"},
                {"Key": prefix + "sample-pubmed27n0100-" + "d" * 16 + ".json"},
                {"Key": prefix + "full-pubmed27n0200-" + "e" * 16 + ".json.part"},
            ]
        },
    ]
    assert store.latest("full") == latest
    pages.assert_called_once_with(Bucket="lab-example", Prefix=prefix + "full-")
    pages.return_value.append(
        {"Contents": [{"Key": prefix + "full-pubmed26n10000-" + "c" * 16 + ".json"}]}
    )
    with pytest.raises(ValueError, match="--snapshot"):
        store.latest("full")
    pages.return_value = []
    assert store.latest("full", allow_empty=True) is None
    with pytest.raises(ValueError, match="No published"):
        store.latest("full")


@pytest.mark.parametrize("pin", [False, True])
def test_query_without_local_root(tmp_path, monkeypatch, pin):
    import sys

    from warehouse import __main__ as cli

    src = tmp_path / "seed"
    m = build(src, [raw(src, 1, article(9))])
    store = Mock()
    store.latest.return_value = snapshot.name(m)
    store.exists.return_value = False
    store.manifest.return_value = m
    monkeypatch.setattr(cli, "R2", lambda: store)
    store.base = f"{src}/"
    monkeypatch.chdir(tmp_path)
    mode = ["--snapshot", snapshot.name(m)] if pin else ["--remote"]
    query = """select case when count(*)=1 and min(pmid)=9
          and current_setting('temp_directory')='' then 1 else error('bad view') end
          from articles"""
    monkeypatch.setattr(sys, "argv", ["warehouse", "query", *mode, query])
    cli.main()
    assert list(tmp_path.iterdir()) == [src]
    if pin:
        store.latest.assert_not_called()
    else:
        store.latest.assert_called_once_with("full")
    store.manifest.assert_called_once_with(snapshot.name(m))


def test_remote_refresh_only_new_inputs_and_manifest_last(tmp_path, monkeypatch):
    import shutil

    from warehouse import refresh

    # Treat the seed directory as a remote store. New data can only reach it
    # through the same create-only transfer path as a normal R2 publication.
    remote = tmp_path / "bucket"
    seed = raw(remote, 1, article(1) + article(2))
    parent = build(remote, [seed])
    scratch = tmp_path / "ram"
    scratch.mkdir()
    monkeypatch.setattr(refresh, "RAM", scratch)
    monkeypatch.setattr(refresh, "PART_FILES", 1)
    client = Mock()
    client.discover.return_value = [
        snapshot.source(seed),
        acquire.Source("updatefiles", "pubmed26n0002.xml.gz"),
        acquire.Source("updatefiles", "pubmed26n0003.xml.gz"),
    ]
    monkeypatch.setattr(refresh, "NLM", lambda: client)
    changes = {2: article(1, "New") + article(3) + delete(2), 3: delete(3) + article(4)}

    def fetch(root, file):
        assert root.parent == scratch
        return raw(root, file.number, changes[file.number]), False

    client.fetch.side_effect = fetch
    store = Mock(base=f"{remote}/")
    inventory = {o.key: (o.size, o.md5) for o in storage.snapshot_objects(parent)}
    latest = [snapshot.name(parent)]
    store.latest.side_effect = lambda scope, **kwargs: latest[-1]
    store.manifest.side_effect = lambda key: json.loads(
        (remote / "snapshots" / f"{key}.json").read_bytes()
    )
    store.inventory.side_effect = lambda: dict(inventory)
    sent = []

    def put(root, obj):
        assert obj.key not in inventory
        path = remote / obj.path
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / obj.path, path)
        assert acquire.hash_file(path, "md5") == obj.md5
        inventory[obj.key] = (obj.size, obj.md5)
        sent.append(obj.key)
        if obj.path.startswith("snapshots/"):
            latest.append(path.stem)

    store.put.side_effect = put
    manifest = refresh.refresh(store, "full", 1)
    assert client.fetch.call_count == 2 and manifest["stats"]["articles"] == 2
    assert len(sent) == 6 and [i for i, k in enumerate(sent) if "/snapshots/" in k] == [2, 5]
    assert manifest["parent"] == latest[-2] and snapshot.name(manifest) == latest[-1]
    assert not list(scratch.iterdir())
    with snapshot.connect(None) as db:
        snapshot.views(db, f"{remote}/", manifest["parts"])
        rows = db.sql("select pmid,title from articles order by pmid").fetchall()
        assert rows == [(1, "New text & 2."), (4, "Example text & 2.")]
    assert refresh.refresh(store, "full", 1) == manifest
    assert client.fetch.call_count == 2 and store.put.call_count == 6
    assert snapshot.current(remote, "full") == parent
    del inventory[sent[0]]
    with pytest.raises(ValueError, match="Missing published"):
        refresh.refresh(store, "full", 1)


@pytest.mark.parametrize("remote_parent", [True, False])
def test_refresh_refuses_stale_parent(tmp_path, monkeypatch, remote_parent):
    m = build(tmp_path, [raw(tmp_path, 1, article(1))])
    child = build(tmp_path, [*m["sources"], raw(tmp_path, 2, article(2))])
    store = Mock()
    store.latest.return_value = "full-pubmed26n0002-" + "f" * 16
    store.inventory.return_value = {}
    verify = Mock()
    monkeypatch.setattr(storage, "verify_remote", verify)
    with pytest.raises(ValueError, match="advanced"):
        storage.publish_snapshot(tmp_path, child, store, 1, remote_parent=remote_parent)
    store.put.assert_not_called()
    verify.assert_not_called()
    store.latest.side_effect = [snapshot.name(m), store.latest.return_value]
    store.inventory.return_value = {o.key: (o.size, o.md5) for o in storage.snapshot_objects(child)}
    with pytest.raises(ValueError, match="advanced"):
        storage.publish_snapshot(tmp_path, child, store, 1, remote_parent=remote_parent)
    verify.assert_called_once()
    store.put.assert_not_called()


def test_first_publication_requires_fresh_sequence(tmp_path):
    m = build(tmp_path, [raw(tmp_path, 1, article(1))])
    store = Mock()
    for key in (None, snapshot.name(m), "full-pubmed25n2000-" + "f" * 16):
        store.latest.return_value = key
        storage.check_parent(store, m)
    for epoch in ("26", "27"):
        store.latest.return_value = "full-pubmed" + epoch + "n0001-" + "f" * 16
        with pytest.raises(ValueError, match="advanced"):
            storage.check_parent(store, m)


def test_remote_cli_defaults_and_write_guard(tmp_path, monkeypatch, capsys):
    import sys

    from warehouse import __main__ as cli

    m = build(tmp_path, [raw(tmp_path, 1, article(1))])
    store = Mock()
    store.manifest.return_value = m
    store.latest.return_value = snapshot.name(m)
    store.exists.return_value = False
    monkeypatch.setattr(cli, "R2", lambda: store)
    store.base = f"{tmp_path}/"
    monkeypatch.chdir(tmp_path)
    capsys.readouterr()

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["warehouse", *args])
        cli.main()

    run("status")
    assert "R2 " + snapshot.name(m) in capsys.readouterr().out
    run("query", "select pmid from articles")
    assert "pmid" in capsys.readouterr().out
    run("query", "EXPLAIN ANALYZE SELECT pmid FROM articles")
    profile = capsys.readouterr().out
    assert "Total Time" in profile and "explain_value" not in profile
    store.put_scratch.return_value = ("r2://example", None)
    run("query", "--scratch", "select pmid from articles")
    assert capsys.readouterr().out.strip() == "r2://example"
    assert store.put_scratch.call_args.args[1:] == (1, snapshot.name(m))
    for text in ("select 1; select 2", "copy (select 1) to 'oops'", "create table bad(i int)"):
        with pytest.raises(SystemExit, match="single SELECT"):
            run("query", text)
    assert not (tmp_path / "oops").exists()
    assert store.put_scratch.call_count == 1


def test_cache_keys_bind_file_number_and_reject_same_size_corruption(tmp_path):
    first = raw(tmp_path, 1, article(2))
    second = raw(tmp_path, 2, article(2))
    assert first["md5"] == second["md5"]
    a = stage.stage_one(tmp_path, first)
    b = stage.stage_one(tmp_path, second)
    assert a.key != b.key
    output = Path(b.output)
    data = bytearray(output.read_bytes())
    data[100] ^= 1
    output.write_bytes(data)
    with pytest.raises(ValueError, match="Bad cache"):
        stage.stage_one(tmp_path, second)


def test_bucket_configuration_selects_one_destination(monkeypatch):
    monkeypatch.setenv("R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("R2_BUCKET", "lab-example")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "fake-id")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "fake-value")
    client = Mock()
    monkeypatch.setattr(storage.boto3, "client", lambda *args, **kwargs: client)
    store = storage.R2()
    assert store.base == "r2://lab-example/pubmed/v1/"
    client.head_object.return_value = {"ContentLength": 16}
    assert store.exists("item")
    client.head_object.assert_called_once_with(Bucket="lab-example", Key="pubmed/v1/item")
