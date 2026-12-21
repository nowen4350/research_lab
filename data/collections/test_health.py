import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import fetch, health, health_pmc

HERE = Path(__file__).parent
GROUPS = health.groups()


def fda(records, **page):
    page = {"skip": 0, "limit": len(records), "total": len(records)} | page
    return zipped({"x.json": json.dumps({"meta": {"results": page}, "results": records}).encode()})


def zipped(files):
    return ZipFile(io.BytesIO(fetch.packed(files)))


def load(source, archive):
    db = duckdb.connect()
    health.materialize(db, "test", archive, source)
    for table, check in source.checks.items():
        total, valid = db.execute(
            f"SELECT count(*), count(*) FILTER (WHERE {check}) FROM {table}"
        ).fetchone()
        assert total == valid > 0
    return db


def test_groups_and_locks():
    tables = [t for g in GROUPS.values() for s in g.values() for t in s.checks]
    assert len(tables) == len(set(tables)) == 16
    for group, catalog in GROUPS.items():
        lock = json.loads((HERE / f"health-{group}.json").read_bytes())
        assert lock["collection"] == group
        assert {k: r["url"] for k, r in lock["sources"].items()} == {
            k: s.url for k, s in catalog.items()
        }
        assert lock["counts"].keys() == {t for s in catalog.values() for t in s.checks}
        assert all(lock["counts"].values())


def test_approvals_keep_nested_rows_and_missing_values():
    records = [
        {
            "application_number": "NDA000001",
            "sponsor_name": "INVENTED",
            "submissions": [
                {"submission_type": "ORIG", "submission_number": "1"},
                {"submission_type": "SUPPL", "submission_number": "2"},
            ],
        },
        {
            "application_number": "BLA000002",
            "submissions": [{"submission_type": "ORIG"}],
            "products": [{"product_number": "001", "active_ingredients": [{"name": "X"}]}],
        },
    ]
    source = GROUPS["openfda-drug-v1"]["approvals"]
    db = load(source, fda(records))
    assert db.execute(
        "SELECT application_number, ordinal, submission_number FROM drug_submissions ORDER BY ALL"
    ).fetchall() == [("BLA000002", "1", None), ("NDA000001", "1", "1"), ("NDA000001", "2", "2")]
    assert db.execute("SELECT active_ingredients->>'$[0].name' FROM drug_products").fetchall() == [
        ("X",)
    ]


def test_events_and_partition_bounds():
    record = {
        "safetyreportid": "1",
        "receivedate": "20260701",
        "patient": {
            "patientsex": "2",
            "drug": [{"medicinalproduct": "A"}, {"medicinalproduct": "B"}],
            "reaction": [{"reactionmeddrapt": "Nausea"}],
        },
    }
    source = GROUPS["openfda-drug-v1"]["events"]
    db = load(source, fda([record], skip=10, limit=5, total=11))
    assert db.execute("SELECT patientsex FROM event_reports").fetchall() == [("2",)]
    assert db.execute("SELECT count(*) FROM event_drugs").fetchone() == (2,)
    with pytest.raises(ValueError, match="Incomplete"):
        load(source, fda([record], skip=0, limit=5, total=11))


XML = b"""<article article-type="research-article"><front><journal-meta><journal-title-group>
<journal-title>Invented</journal-title></journal-title-group></journal-meta><article-meta>
<article-id pub-id-type="pmid">7</article-id><title-group><article-title>Drug <italic>X</italic>-1
</article-title></title-group><pub-date><year>2024</year></pub-date></article-meta></front>
<body><p>Lead.</p><sec><title>Methods</title><p>One.</p><p>Two.</p><sec><title>Sub</title>
<p>H<sub>2</sub>O</p></sec></sec><sec><title>Empty</title></sec></body></article>"""


def test_article_sections():
    files = {
        "selection.json": json.dumps({"PMC1.2": ["unused", "CC BY"]}).encode(),
        "PMC1.2.xml": XML,
    }
    source = GROUPS["pmc-drug-safety-v1"]["pmc"]
    db = load(source, zipped(files))
    assert db.execute("SELECT pmcid, version, pmid, doi, title FROM articles").fetchall() == [
        ("PMC1", "2", "7", None, "Drug X-1")
    ]
    assert db.execute("SELECT heading, body FROM article_sections ORDER BY ordinal").fetchall() == [
        (None, "Lead."),
        ("Methods", "One. Two. Sub H2O"),
    ]
    with pytest.raises(ValueError, match="differs"):
        load(source, zipped(files | {"PMC9.1.xml": XML}))


def test_pinned_download_rejects_changed_article(monkeypatch, tmp_path):
    md5 = hashlib.md5(XML).hexdigest()
    selection = {"query": "q", "matched": 1, "excluded": {}, "articles": {"PMC1.2": [md5, "CC0"]}}
    path = tmp_path / "selection.json"
    path.write_text(health_pmc.encode(selection))
    assert json.loads(path.read_text()) == selection
    monkeypatch.setattr(health_pmc, "SELECTION", path)
    source = GROUPS["pmc-drug-safety-v1"]["pmc"]
    monkeypatch.setattr(health_pmc, "get", lambda url: XML)
    first, meta = health.download(source)
    assert (first, meta) == health.download(source)
    load(source, ZipFile(io.BytesIO(first)))
    monkeypatch.setattr(health_pmc, "get", lambda url: XML + b" ")
    with pytest.raises(ValueError, match="pinned"):
        health.download(source)


def test_committed_selection():
    selection = json.loads(health_pmc.SELECTION.read_text())
    articles = selection["articles"]
    assert selection["matched"] == len(articles) + sum(selection["excluded"].values())
    assert {license for _, license in articles.values()} <= health_pmc.LICENSES
    assert len({a.split(".")[0] for a in articles}) == len(articles)
