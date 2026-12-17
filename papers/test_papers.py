"""Exercise the paper interface on synthetic native and reading databases."""

import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from warehouse import demo
from warehouse.records import SCHEMA

from papers import library
from papers.catalog import Catalog
from papers.index import build, connect
from papers.library import Library, Unavailable
from papers.query import Query, identify
from papers.server import Jobs, PaperServer


def installed(root):
    pubmed, arxiv = root / "native.duckdb", root / "reading.duckdb"
    rows = [
        dict(
            pmid=2,
            year=2022,
            title="Data for rare disease",
            abstract="Knowledge graphs",
            reference_pmids=[11, 11, 9, 3],
            authors=[{"collective_name": "Group"}],
            mesh=[{"descriptor": "Rare Conditions"}],
        ),
        dict(
            pmid=11,
            year=2022,
            title="Rare diseases and knowledge graphs",
            abstract=None,
            reference_pmids=[9, 3, 11],
        ),
        dict(
            pmid=3,
            year=2019,
            title="A rare-disease knowledge graph",
            doi="10.1111/example",
            abstract="Café research on data. <test>",
        ),
        dict(
            pmid=5,
            year=2024,
            title="Rare disease knowledge graph",
            publication_types=["Retracted Publication"],
        ),
        dict(pmid=13, year=None, title="Rare disease data", reference_pmids=[]),
        dict(pmid=17, year=2020, title=None, abstract="Data on rare diseases"),
    ]
    with duckdb.connect(str(pubmed)) as db:
        db.execute("CREATE TABLE snapshot AS SELECT 'test' AS id, 'Invented' AS credit")
        db.register("input_rows", pa.Table.from_pylist(rows, schema=SCHEMA))
        db.execute("CREATE TABLE articles AS SELECT * FROM input_rows")
    with duckdb.connect(str(arxiv)) as db:
        db.execute("""
           CREATE TABLE papers AS SELECT *, 'Imaginary' AS authors, ['cs.AI'] AS categories,
               'cs.AI' AS primary_category, submitted AS updated, NULL AS journal_ref,
               32 AS word_count
           FROM (VALUES
             ('2201.00001', DATE '2022-01-02','Data about rare diseases','Graph',true,5,NULL),
             ('cs/9601001', DATE '1996-01-01','A graph','Rare disease',true,9,'10.1111/example'),
             ('2401.00001', DATE '2024-01-02','A graph of data','Abstract',false,NULL,NULL)
           ) t(arxiv_id,submitted,title,abstract,has_text,citation_count,doi)
        """)
    config = {}
    for source, database in (("pubmed", pubmed), ("arxiv", arxiv)):
        build(source, database, root / source, batch=2)
        config[source] = {"database": str(database), "index": str(root / source)}
    links = root / "links.parquet"
    pq.write_table(
        pa.table(
            {"preprint": ["arxiv:cs/9601001"], "article": ["pmid:3"], "doi": ["10.1111/example"]}
        ),
        links,
    )
    return Library({**config, "links": str(links)})


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    return installed(tmp_path_factory.mktemp("papers"))


def ids(data):
    return [row["ref"] for row in data["hits"]]


def test_native_pipeline_demo(tmp_path):
    root = tmp_path / "demo"
    demo.build(root)
    path = root / "native/full.duckdb"
    counts = build("pubmed", path, tmp_path / "index", batch=2)
    assert counts["records"] == 3
    catalog = Catalog("pubmed", tmp_path / "index", path)
    assert catalog.show("pmid:4")["references"] == ["pmid:1"]
    assert catalog.overlap(["pmid:3", "pmid:4"])["shared_total"] == 1


def test_scope_quotes_diacritics_and_status(lib):
    assert lib.info()["collections"]["pubmed"]["counts"] == {
        "records": 6,
        "titles": 5,
        "abstracts": 3,
        "flagged": 1,
        "bodies": 0,
        "with_counts": 0,
    }
    result = lib.search(Query('"rare disease*" "knowledge graph"*'))
    assert ids(result) == ["pmid:11", "pmid:3"]
    assert result["years"] == {"2019": 1, "2022": 1}
    assert ids(lib.search(Query("cafe", scope="abstract"))) == ["pmid:3"]
    assert ids(lib.search(Query('"rare disease*" "knowledge graph*"', scope="abstract"))) == [
        "pmid:11",
        "pmid:2",
        "pmid:3",
    ]
    assert lib.search(Query('"disease knowledge"', scope="abstract"))["total"] == 1
    assert lib.show("PMID:5")["flagged"]
    assert lib.show("pmid:2")["authors"] == "Group"
    assert lib.show("pmid:2")["subjects"] == ["Rare Conditions"]
    assert lib.show("pmid:17")["title"] == ""
    assert lib.show("pmid:11")["abstract"] == ""
    assert lib.search(Query("nonesuch"))["total"] == 0


def test_global_paging_is_stable(lib):
    result = lib.search(Query("data", scope="abstract"))
    assert result["total"] == 6
    assert sum(result["years"].values()) == 6
    assert result["sources"]["pubmed"]["total"] == 4
    assert ids(result) == [
        "arxiv:2401.00001",
        "arxiv:2201.00001",
        "pmid:2",
        "pmid:17",
        "pmid:3",
        "pmid:13",
    ]
    for order in ["newest", "oldest"]:
        for n in [1, 2, 4]:
            wanted = lib.search(Query("rare", scope="abstract", order=order))
            refs = []
            for i in range(0, wanted["total"], n):
                page = lib.search(Query("rare", scope="abstract", order=order, limit=n, offset=i))
                assert page["years"] == wanted["years"]
                refs.extend(ids(page))
            assert refs == ids(wanted)
            assert refs[-1] == "pmid:13"
    assert ids(lib.search(Query("rare", after=2022, before=2022))) == [
        "arxiv:2201.00001",
        "pmid:11",
        "pmid:2",
    ]


def test_available_counts_and_doi_links(lib):
    assert ids(lib.search(Query("graph", source="arxiv", order="cited", scope="abstract"))) == [
        "arxiv:cs/9601001",
        "arxiv:2201.00001",
    ]
    assert ids(lib.search(Query("graph", source="arxiv", available=True))) == ["arxiv:cs/9601001"]
    assert lib.show("pmid:3")["same_doi"] == [{"ref": "arxiv:cs/9601001", "doi": "10.1111/example"}]
    assert lib.show("arxiv:cs/9601001")["same_doi"][0]["ref"] == "pmid:3"
    assert "references" not in lib.show("arxiv:cs/9601001")
    assert lib.show("arxiv:2401.00001")["cites"] is None
    with ThreadPoolExecutor(max_workers=3) as pool:
        assert len(list(pool.map(lib.show, ["arxiv:cs/9601001"] * 3))) == 3


def test_directed_overlap_and_missing(lib):
    assert lib.show("pmid:2")["references"] == ["pmid:11", "pmid:9", "pmid:3"]
    refs = ["pmid:2", "pmid:11", "pmid:13"]
    report = lib.overlap(refs)
    assert report["distinct"] == 3 and report["shared_total"] == 2
    assert report["shared"][0] == {"ref": "pmid:9", "missing": True, "cited_by": refs[:2]}
    assert report["papers"][0]["cites_selected"] == ["pmid:11"]
    assert report["papers"][2]["recorded"] == 0
    assert [row["ref"] for row in lib.cards(["pmid:11", "pmid:3", "pmid:11"])] == [
        "pmid:11",
        "pmid:3",
        "pmid:11",
    ]
    for bad in [[], ["pmid:2"] * 2, ["pmid:2", "arxiv:cs/9601001"], ["pmid:3", "pmid:9"]]:
        with pytest.raises(ValueError):
            lib.overlap(bad)


@pytest.mark.parametrize(
    "q",
    [
        "",
        " ",
        '"unclosed',
        '"two"words',
        "(*)",
        "ab*",
        "cat*dog",
        "a " * 13,
        "a" * 301,
        "a\nb",
        '""',
    ],
)
def test_reject_invalid_grammar(q):
    with pytest.raises(ValueError):
        Query(q)


def test_treat_syntax_as_data(lib):
    assert lib.search(Query("rare OR disease"))["total"] == 0
    assert lib.search(Query("data'; DROP TABLE docs;"))["total"] == 0
    assert lib.search(Query("data"))["total"] == 4
    for ref in ("pmid:0", "12", "arxiv:../../db", "pmid:123/4", "arxiv:1234.56789v1", None):
        with pytest.raises(ValueError):
            identify(ref)
    for kwargs in (
        {"after": 2021, "before": 2019},
        {"source": "other"},
        {"offset": -1},
        {"limit": True},
        {"order": "cited"},
        {"scope": "body"},
        {"available": True},
        {"scope": "authors"},
    ):
        with pytest.raises(ValueError):
            Query("data", **kwargs)


def test_offline_text_and_match_integrity(lib, tmp_path, monkeypatch):
    root = tmp_path / "mirror"
    folder = root / "cache/arxiv-cs%2F9601001"
    folder.mkdir(parents=True)
    body = folder / "paper.md"
    body.write_text("Graph of graphs.\nAnother graph.")
    matches = root / "matches"
    matches.mkdir()
    file = matches / ("a" * 64 + ".parquet")
    table = pa.table({"arxiv_id": ["cs/9601001", "2201.00001"]})
    pq.write_table(
        table.replace_schema_metadata({"selection": file.stem, "revision": "test"}), file
    )

    def command(command, *, args, **kwargs):
        if command == ["search"]:
            assert args == ["--limit", "0", "--", "graph"]
            return dict(
                ids=str(file),
                count=2,
                terms=["graph"],
                cache_hit=False,
                revision="test",
                scope={"papers": 2},
            )
        assert args == ["cs/9601001"]
        return dict(
            arxiv_id="cs/9601001", file=str(body), requests=0, text_bytes=body.stat().st_size
        )

    reader = Library(
        {**lib.config, "texts": {"folder": str(root), "search": ["search"], "read": ["read"]}}
    )
    monkeypatch.setattr(library, "execute", command)
    q = Query("graph", source="arxiv", scope="body", after=2000)
    assert ids(reader.search(q)) == ["arxiv:2201.00001"]
    assert reader.passage("arxiv:cs/9601001", "graph")["match"] == 0
    assert reader.passage("arxiv:cs/9601001", "graph", 5)["match"] == 9
    assert not reader.passage("arxiv:cs/9601001", "abc")["found"]
    with pytest.raises(ValueError):
        reader.passage("pmid:2")
    pq.write_table(table, file)
    with pytest.raises(Unavailable):
        reader.search(q)


def test_resume_and_partial_index(lib, tmp_path):
    src = Path(lib.config["pubmed"]["database"])
    original = src.read_bytes()
    folder = tmp_path / "doc"
    counts = build("pubmed", src, folder, batch=3)
    with pytest.raises(FileExistsError):
        build("pubmed", src, folder, batch=3)
    manifest = folder / "manifest.json"
    manifest.rename(folder / "old.json")
    with pytest.raises(FileNotFoundError):
        Catalog("pubmed", folder, src)
    with pytest.raises(ValueError, match="another snapshot"):
        build("pubmed", src, folder, batch=4)
    assert build("pubmed", src, folder, batch=3) == counts
    part = folder / "0000000000.sqlite3"
    with closing(connect(part)) as db:
        assert (
            db.execute("SELECT title,abstract FROM words WHERE words MATCH 'rare'").fetchall()
            == [(None, None)] * 3
        )
    part.write_bytes(b"partial")
    with pytest.raises(ValueError, match="inconsistent"):
        Catalog("pubmed", folder, src)
    assert src.read_bytes() == original


def test_missing_worker_and_real_worker_protocol(lib):
    path = lib.config["pubmed"]
    worker = [
        sys.executable,
        "-B",
        "-m",
        "papers.worker",
        "pubmed",
        path["index"],
        path["database"],
    ]
    proxy = Library({**lib.config, "pubmed": {"command": worker}})
    assert proxy.search(Query("data")) == lib.search(Query("data"))
    assert proxy.show("pmid:2") == lib.show("pmid:2")
    with pytest.raises(ValueError, match="absent"):
        proxy.show("pmid:100")
    broken = Library({**lib.config, "pubmed": {"command": ["missing-paper-worker-test"]}})
    with pytest.raises(Unavailable):
        broken.search(Query("data"))
    assert broken.search(Query("graph", source="arxiv"))["total"] == 2


def test_one_job_per_request():
    gate = threading.Event()

    class Slow:
        count = 0

        def request(self, message):
            self.count += 1
            gate.wait(timeout=3)
            return 10

    slow = Slow()
    jobs = Jobs(slow)
    try:
        message = {"op": "search", "query": {"q": "slow", "scope": "body"}}
        one = jobs.handle(message)
        assert one["pending"]
        assert one == jobs.handle(message)
        gate.set()
        assert jobs.items[one["id"]][1].result(timeout=3) == 10
        assert jobs.handle({"op": "poll", "id": one["id"]}) == {"result": 10}
        assert jobs.handle(message) == {"result": 10}
        assert slow.count == 1
    finally:
        gate.set()
        jobs.close()


def test_reader_routes_and_worker_errors(lib):
    with PaperServer(lib, base="/papers/") as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def fetch(path="", message=None, **headers):
            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=10)) as client:
                if message is not None:
                    client.request(
                        "POST",
                        "/papers/api",
                        json.dumps(message),
                        {"Content-Type": "application/json", **headers},
                    )
                else:
                    client.request("GET", "/papers/" + path, headers=headers)
                response = client.getresponse()
                assert response.getheader("Cache-Control") == "no-store"
                data = response.read()
                return response.status, json.loads(data) if message else data

        def request(message):
            for _ in range(100):
                status, data = fetch(message=message)
                if status != 202:
                    return status, data
                message = {"op": "poll", "id": data["id"]}
                time.sleep(0.02)
            pytest.fail("Local request did not complete")

        try:
            for name in ("", "papers.css", "papers.js"):
                code, asset = fetch(name)
                assert code == 200 and len(asset) > 500
            assert fetch("manifest.json")[0] == 404
            assert fetch(Host="other.invalid")[0] == 403
            assert fetch(message={"op": "info"}, Origin="https://other.invalid")[0] == 403
            message = {"op": "search", "query": {"q": "rare"}}
            assert request(message) == (200, {"result": lib.search(Query("rare"))})
            assert request({"op": "search", "query": {"q": "rare", "limit": -1}})[0] == 400
            assert request({"op": "poll", "id": "missing"})[0] == 400
            assert request({"op": "raw"})[0] == 400
        finally:
            server.shutdown()
            thread.join(timeout=5)
