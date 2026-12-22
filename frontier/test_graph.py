"""Directed paper links are portable across otherwise private notebooks."""

import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import graph
import pytest
import question_ledger as book

EXAMPLE = book.HERE / "graphs/evidence.context.json"
KEY = "evidence.context"
SOURCE = "pmid:39330010"
TARGET = "pmid:24261372"


def link(source=SOURCE, target=TARGET, relation="lead", **fields):
    data = {"source": source, "target": target, "relation": relation}
    if relation == "cites":
        data["snapshot"] = "fixture"
    else:
        data.update(author="reviewer", locator="Results, table 1", reason="Compare denominators")
    return {**data, **fields}


def document(*links):
    return {"version": 1, "question": KEY, "links": list(links)}


def cli(db, *args, stdin=None, ok=True):
    p = subprocess.run(
        [sys.executable, book.HERE, "--db", db, "--json", *args],
        text=True,
        input=stdin,
        capture_output=True,
    )
    if ok:
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)
    assert p.returncode == 2 and not p.stdout and "Traceback" not in p.stderr
    return p.stderr


def test_example_round_trip_and_direction(tmp_path):
    a, b = tmp_path / "one.db", tmp_path / "two.db"
    demo = graph.parse(EXAMPLE.read_bytes())
    assert cli(a, "init")["links_added"] >= len(demo["links"]) > 0
    assert cli(a, "init")["links_added"] == 0
    assert cli(a, "graph", KEY) == demo
    assert (
        cli(a, "graph", KEY, "--source", SOURCE, "--relation", "first_read")["links"][0]["target"]
        == TARGET
    )
    callers = cli(a, "graph", KEY, "--target", TARGET)["links"]
    assert [e["relation"] for e in callers] == ["cites", "cites", "first_read"]
    assert "No matching" in cli(
        a, "graph", KEY, "--source", SOURCE, "--relation", "cites", ok=False
    )
    with book.connect(b, create=True) as db:
        book.seed(
            db,
            [
                {
                    "id": KEY,
                    "track": "fixture",
                    "kind": "collect",
                    "priority": 2,
                    "minutes": 4,
                    "question": "What next?",
                    "reason": "Shortlist",
                    "test": "Check links",
                    "next_step": "Look up papers",
                }
            ],
        )
        book.log(db, KEY, "editor", "note", "Private notebook")
    assert cli(b, "import-graph", EXAMPLE)["added"] == len(demo["links"])
    assert cli(b, "graph", KEY) == demo
    assert cli(b, "show", KEY)["history"][-1]["body"] == "Private notebook"


def test_stream_from_show_and_overlap_and_add_interpretation(tmp_path):
    path = tmp_path / "questions.db"
    cli(path, "init")
    overlap = {
        "snapshot": "fixture",
        "papers": [
            {"ref": "pmid:1", "cites_selected": ["pmid:2"]},
            {"ref": "pmid:2", "cites_selected": []},
        ],
        "shared": [{"ref": "pmid:3", "cited_by": ["pmid:1", "pmid:2"]}],
    }
    assert cli(path, "cite", KEY, stdin=json.dumps(overlap))["added"] == 1
    payload = json.dumps(
        {
            "ref": "pmid:1",
            "references": ["pmid:1", "pmid:2", "pmid:4"],
            "abstract": "not exported",
            "snapshot": "fixture",
        }
    )
    assert cli(path, "cite", KEY, stdin=payload) == {"question": KEY, "added": 1, "unchanged": 1}
    assert (
        cli(
            path,
            "relate",
            KEY,
            "pmid:1",
            "supported_by",
            "pmid:2",
            "Second analysis",
            "--at",
            "Table 3",
            "--by",
            "reader",
        )["added"]
        == 1
    )
    assert "invalid choice" in cli(
        path,
        "relate",
        KEY,
        "pmid:1",
        "cites",
        "pmid:9",
        "made up",
        "--at",
        "Results",
        "--by",
        "reader",
        ok=False,
    )
    data = cli(path, "graph", KEY, "--source", "pmid:1")
    assert [(e["relation"], e["target"]) for e in data["links"]] == [
        ("cites", "pmid:2"),
        ("cites", "pmid:4"),
        ("supported_by", "pmid:2"),
    ]
    assert "not exported" not in json.dumps(data)


def test_schema_upgrade_preserves_existing_database(tmp_path):
    old = tmp_path / "old.db"
    with sqlite3.connect(old) as db:
        db.row_factory = sqlite3.Row
        db.executescript((book.HERE / "schema.sql").read_text())
        book.seed(db, json.loads((book.HERE / "agenda.json").read_bytes()))
        book.log(db, KEY, "owner", "note", "untouched")
    db.close()
    assert "init --empty" in cli(old, "graph", KEY, ok=False)
    assert cli(old, "init", "--empty")["links_added"] == 0
    with book.connect(old) as db:
        assert book.brief(db, KEY)["history"][-1]["body"] == "untouched"
        assert db.execute("SELECT count(*) FROM paper_links").fetchone()[0] == 0
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_rollback_and_concurrent_replay(tmp_path):
    path = tmp_path / "book.db"
    cli(path, "init")
    doc = document(link("arxiv:1207.1394", "pmid:42"))

    def attempt(_):
        with book.connect(path) as db:
            return graph.load(db, doc)["added"]

    with ThreadPoolExecutor(max_workers=3) as pool:
        assert sum(pool.map(attempt, range(6))) == 1
    with book.connect(path) as db:
        before = graph.select(db, KEY)
        with pytest.raises(ValueError, match="Conflicting"):
            graph.load(db, document(link(), link("arxiv:1207.1394", "pmid:42", locator="Other")))
        with pytest.raises(sqlite3.IntegrityError):
            graph.load(db, document(link(), link(target="pmid:12", relation="first_read")))
        with pytest.raises(ValueError, match="Unknown question"):
            graph.load(db, {**doc, "question": "no.such"})
        assert graph.select(db, KEY) == before
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


@pytest.mark.parametrize(
    "bad",
    [
        document(),
        document(link(), link()),
        document(link(target=SOURCE)),
        document(link(reason=" ")),
        document(link(reason="title\nabstract")),
        document(link(target="pmid:001")),
        document(link(source="pmid:1.5")),
        document(link(relation="related")),
        document(link(extra="abstract")),
        document(link(relation="cites", author="reader")),
        document(link(relation="cites", snapshot="")),
        document(link(relation="cites", target="arxiv:1207.1394")),
        document(link(relation="first_read"), link(relation="first_read", target="pmid:3")),
        {**document(link()), "version": True},
        {**document(link()), "details": "private"},
    ],
)
def test_reject_ambiguous_or_unexpected_data(bad):
    with pytest.raises(ValueError):
        graph.validate(bad)


def test_no_inferred_citations():
    with pytest.raises(ValueError, match="Repeated JSON key"):
        graph.parse('{"version":1,"version":2}')
    for payload in [
        {"ref": "pmid:1", "references": []},
        {"papers": []},
        {"papers": [{"ref": "pmid:1", "cites_selected": ["pmid:2"]}]},
        {"ref": "pmid:1", "references": ["pmid:2"]},
        {"ref": "arxiv:1207.1394", "references": ["pmid:3"]},
    ]:
        with pytest.raises(ValueError):
            graph.validate(graph.citations(KEY, payload))


def test_paper_and_dataset_edges_stay_separate(tmp_path):
    db = tmp_path / "questions.db"
    cli(db, "init")
    label = "data:survey:2012"
    source = "pmid:4"
    assert (
        cli(
            db,
            "relate",
            KEY,
            source,
            "uses_data",
            label,
            "National survey",
            "--by",
            "reader",
            "--at",
            "Methods, data sources",
        )["added"]
        == 1
    )
    exported = cli(db, "graph", KEY, "--target", label)
    assert exported["version"] == 2
    assert exported["links"] == [
        link(
            source,
            label,
            "uses_data",
            reason="National survey",
            author="reader",
            locator="Methods, data sources",
        )
    ]
    assert cli(db, "graph", KEY, "--relation", "cites")["version"] == 1
    assert "at least two" in cli(db, "reuse", KEY, label, "pmid:5", ok=False)
    with book.connect(db) as connection:
        assert graph.load(connection, exported)["unchanged"] == 1
        more = [link("pmid:" + str(i), label, "uses_data") for i in (1, 2, 3)]
        # Reciprocal citations count as a single pair. An extra source and a
        # different release do not belong in either denominator.
        edges = [
            link(f"pmid:{s}", f"pmid:{t}", "cites")
            for s, t in ((1, 2), (2, 1), (4, 3), (1, 5), (2, 5), (3, 5), (7, 5))
        ]
        edges.append(link("pmid:7", "data:survey:2013", "uses_data"))
        graph.load(connection, graph.document(KEY, more + edges))
        before = graph.select(connection, KEY)
        with pytest.raises(ValueError, match="Conflicting"):
            graph.load(
                connection, graph.document(KEY, [link("pmid:77"), link(source, label, "uses_data")])
            )
        assert graph.select(connection, KEY) == before
        with pytest.raises(ValueError, match="outside"):
            graph.reuse(connection, KEY, label, "pmid:3")
    counts = cli(db, "reuse", KEY, label, "pmid:5")
    assert counts == {
        "question": KEY,
        "reference": "pmid:5",
        "dataset": label,
        "citation_snapshots": ["fixture"],
        "reports": 4,
        "cite_reference": 3,
        "pairs": 6,
        "direct_pairs": 2,
        "pairs_citing_reference": 3,
        "both": 1,
        "either": 4,
        "neither": 2,
    }


def test_upgrade_with_existing_citations(tmp_path):
    path = tmp_path / "v1.sqlite3"
    # Build exactly the older table layout in a temporary notebook.
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        db.executescript((book.HERE / "schema.sql").read_text())
        book.seed(db, json.loads((book.HERE / "agenda.json").read_bytes()))
        old_sql = (
            (book.HERE / "paper-links.sql")
            .read_text()
            .split("CREATE TABLE IF NOT EXISTS dataset_links")[0]
        )
        db.executescript(old_sql + "\nCOMMIT;")
        original = document(link())
        graph.load(db, original)
        assert graph.select(db, KEY) == original
        use = graph.document(KEY, [link(SOURCE, "data:study:v2", "uses_data")])
        with pytest.raises(ValueError, match="init --empty"):
            graph.load(db, use)
    db.close()
    cli(path, "init", "--empty")
    with book.connect(path) as db:
        assert graph.select(db, KEY) == original
        assert graph.load(db, use)["added"] == 1
        assert graph.select(db, KEY, relation="lead") == original
        assert graph.select(db, KEY, relation="uses_data") == use
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


@pytest.mark.parametrize(
    "bad",
    [
        document(link(SOURCE, "data:project:v1", "uses_data")),
        {**document(link()), "version": 2},
        graph.document(KEY, [link(SOURCE, "pmid:12", "uses_data")]),
        graph.document(KEY, [link(SOURCE, "data:project", "uses_data")]),
        graph.document(KEY, [link(SOURCE, "data:study:", "uses_data")]),
        graph.document(KEY, [link("data:study:1", TARGET, "uses_data")]),
        graph.document(KEY, [link(SOURCE, "data:study:1", "uses_data", snapshot="pretend")]),
        document(link(SOURCE, "data:study:1", "cites")),
        document(link(SOURCE, "data:study:1", "lead")),
    ],
)
def test_dataset_versions_and_targets(bad):
    with pytest.raises(ValueError):
        graph.validate(bad)


def test_reviewed_dataset_example(tmp_path):
    path = tmp_path / "book.db"
    cli(path, "init")
    reviewed = json.loads((book.HERE / "graphs/cca.source.json").read_bytes())
    assert cli(path, "graph", "cca.source") == reviewed
    result = cli(path, "reuse", "cca.source", "data:gbd:2021", "pmid:38642570")
    assert result["reports"] == 11 and result["cite_reference"] == 7
    assert result["pairs"] == 55 and result["neither"] == 32
    assert (
        result["either"]
        == result["direct_pairs"] + result["pairs_citing_reference"] - result["both"]
    )
    assert result["citation_snapshots"] == ["full-pubmed26n1767-e21942ab6af869c6"]
