"""The local question graph stays useful without a server, model or cloud keys."""

import gzip
import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import duckdb
import graph
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import question_ledger as book
from literature import index_screen, search


def question(key, needs=(), **kwargs):
    return {
        "id": key,
        "needs": list(needs),
        "track": "test",
        "priority": 2,
        "kind": "check",
        "question": f"Is {key} verified?",
        "reason": "Decide whether to read more.",
        "test": "Match the reference count.",
        "next_step": "Count the examples.",
        "minutes": 10,
        **kwargs,
    }


def test_identity_isolation_and_rollback(tmp_path):
    path = tmp_path / "queries.sqlite3"
    with pytest.raises(ValueError, match="init"), book.connect(path):
        pass
    with book.connect(path, create=True) as db:
        with pytest.raises(sqlite3.IntegrityError, match="cycle"):
            book.seed(db, [question("x", ["y"]), question("y", ["z"]), question("z", ["x"])])
        assert book.queue(db, ready=False) == []
        with pytest.raises(ValueError, match="Unknown"):
            book.seed(db, [question("a", ["b"])])
        assert book.seed(db, [question("a")]) == 1
        book.log(db, "a", "reader", "challenges", "Different denominator", "pmid:12")
        with pytest.raises(ValueError, match="Different definition"):
            book.seed(db, [question("b"), question("a", priority=3)])
    with book.connect(path, create=True) as db:
        assert book.seed(db, [question("a")]) == 0
        assert len(book.queue(db)) == 1
        assert book.brief(db, "a")["history"][-1]["ref"] == "pmid:12"
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    other = tmp_path / "other.db"
    db = sqlite3.connect(other)
    db.execute("CREATE TABLE unrelated (field TEXT)")
    db.close()
    with pytest.raises(ValueError, match="not a supported"), book.connect(other, create=True):
        pass


def test_question_dependencies_and_reopened_evidence(tmp_path):
    with book.connect(tmp_path / "book.db", create=True) as db:
        book.seed(
            db,
            [
                question("a"),
                question("b", ["a"]),
                question("c", ["a"]),
                question("d", ["b", "c"]),
                question("side", related=["d"], minutes=20),
            ],
        )
        assert [q["id"] for q in book.queue(db, minutes=15)] == ["a"]
        assert book.item(db, "d")["blocked_by"] == 3
        assert {link["kind"] for link in book.brief(db, "d")["links"]} == {"related", "needs"}
        with pytest.raises(ValueError, match="blocked"):
            book.transition(db, "d", "claim", "agent")
        with pytest.raises(sqlite3.IntegrityError):
            book.transition(db, "a", "resolve", "agent", "Missing a source")
        assert book.item(db, "a")["status"] == "ready"
        for key in ("a", "b", "c", "d"):
            book.transition(db, key, "resolve", "agent", "Verified", "repo:check.md")
        assert book.item(db, "d")["status"] == "resolved"
        book.transition(db, "a", "reopen", "agent", "A correction arrived")
        assert book.item(db, "d")["status"] == "blocked"
        assert [r["kind"] for r in book.brief(db, "d")["history"]][-2:] == ["resolved", "reopened"]
        assert book.item(db, "side")["status"] == "ready"
        book.transition(db, "a", "park", "agent", "Awaiting review")
        assert book.item(db, "a")["status"] == "parked"


def test_goal_filter_walks_prerequisites_once_and_reacts_to_state(tmp_path):
    with book.connect(tmp_path / "goals.db", create=True) as db:
        book.seed(
            db,
            [
                question("a"),
                question("b", ["a"]),
                question("c", ["a"], minutes=15),
                question("finish", ["b", "c"]),
                question("related", related=["finish"]),
            ],
        )

        def ready(**opts):
            return [r["id"] for r in book.queue(db, goal="finish", **opts)]

        assert ready() == ["a"]
        assert set(ready(ready=False)) == {"a", "b", "c", "finish"}
        book.transition(db, "a", "claim", "tester")
        assert ready() == []
        book.transition(db, "a", "resolve", "tester", "Found", "pmid:1")
        assert ready(minutes=10) == ["b"]
        assert ready(limit=1) == ["b"]
        assert ready() == ["b", "c"]
        for key in ("b", "c"):
            book.transition(db, key, "resolve", "tester", "Checked", "pmid:2")
        assert ready() == ["finish"]
        book.transition(db, "finish", "resolve", "tester", "Done", "pmid:3")
        assert ready() == []
        book.transition(db, "a", "reopen", "tester", "Correction")
        assert ready() == ["a"]
        with pytest.raises(ValueError, match="Unknown question"):
            book.queue(db, goal="absent")


def test_claim_race_and_expiry(tmp_path):
    path = tmp_path / "claims.sqlite3"
    with book.connect(path, create=True) as db:
        book.seed(db, [question("one")])

    def claim(name):
        with book.connect(path) as db:
            try:
                book.transition(db, "one", "claim", name)
            except ValueError as exc:
                assert "Claimed by" in str(exc)
                return None
            return name

    with ThreadPoolExecutor(max_workers=5) as pool:
        winners = [v for v in pool.map(claim, ["a", "b", "c", "d", "e"]) if v]
    assert len(winners) == 1
    with book.connect(path) as db:
        assert not book.queue(db)
        with pytest.raises(ValueError, match="Claimed by"):
            book.transition(db, "one", "resolve", "other", "premature", "repo:check.md")
        db.execute("UPDATE questions SET expires=unixepoch()-1")
        assert book.queue(db)[0]["status"] == "ready"
        book.transition(db, "one", "claim", "next")
        book.transition(db, "one", "release", "next")
        assert book.item(db, "one")["holder"] is None


def test_duckdb_join_keeps_scope_and_drops_withdrawals(tmp_path):
    gz = tmp_path / "screen.jsonl.gz"
    with gzip.open(gz, "wt") as f:
        print(json.dumps({"snapshot": "synthetic"}), file=f)
        for i, title, labels in [
            (11, "Evidence review", []),
            (12, "Overview", []),
            (13, "Evidence", ["Published Erratum"]),
        ]:
            print(
                json.dumps(
                    [i, 2020, False, True, False, False, title, "evidence paper", None, labels, []]
                ),
                file=f,
            )
    dbfile = tmp_path / "screen.duckdb"
    assert index_screen(gz, dbfile)["papers"] == 3
    with book.connect(tmp_path / "questions.db", create=True) as db:
        book.seed(db, [question("demo")])
        assert search(db, "pubmed", ["paper"], path=dbfile, titles=True)["hits"] == []
        book.log(db, "demo", "worker", "lead", "Read later", "pmid:11")
        result = search(db, "pubmed", ["Evidence", "paper"], path=dbfile)
        assert "four title screens" in result["snapshot"]
        assert [h["ref"] for h in result["hits"]] == ["pmid:11", "pmid:12"]
        assert result["hits"][0]["mentioned_in"] == ["demo"]
        unseen = search(db, "pubmed", ["paper"], path=dbfile, unseen=True)
        assert [r["ref"] for r in unseen["hits"]] == ["pmid:12"]
        assert not search(db, "pubmed", ["paper' or true --"], path=dbfile)["hits"]
        graph.load(
            db,
            graph.citations(
                "demo", {"ref": "pmid:11", "references": ["pmid:12"], "snapshot": "fixture"}
            ),
        )
        hits = search(db, "pubmed", ["paper"], path=dbfile)["hits"]
        assert [r["mentioned_in"] for r in hits] == [["demo"], ["demo"]]
        assert search(db, "pubmed", ["paper"], path=dbfile, unseen=True)["hits"] == []


def test_arxiv_query(tmp_path):
    f = tmp_path / "cs.parquet"
    pq.write_table(
        pa.table(
            {
                "arxiv_id": ["1234.1"],
                "submitted": [date(2010, 1, 1)],
                "title": ["Test preprint"],
                "abstract": ["Test"],
                "doi": ["x"],
            }
        ),
        f,
    )
    manifest = {"version": 1, "layout": 1, "parts": {f.name: {"bytes": f.stat().st_size}}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    with book.connect(tmp_path / "notes.db", create=True) as db:
        found = search(db, "arxiv", ["preprint"], path=tmp_path)
        assert found["hits"][0]["ref"] == "arxiv:1234.1"
        assert found["hits"][0]["year"] == 2010
        assert found["hits"][0]["mentioned_in"] == []


def test_local_reading_search(tmp_path):
    catalog = tmp_path / "catalog-316"
    catalog.mkdir()
    papers = catalog / "cs.parquet"
    pq.write_table(
        pa.table(
            {
                "arxiv_id": ["a", "b", "c"],
                "submitted": [date(year, 1, 1) for year in (2007, 2020, 2024)],
                "title": ["Decisions", "Evidence", "Evidence"],
                "abstract": ["Evidence", "Decisions", "Plans"],
                "doi": ["x", "y", "z"],
            }
        ),
        papers,
    )
    manifest = {
        "version": 316,
        "layout": 1,
        "parts": {papers.name: {"bytes": papers.stat().st_size}},
    }
    (catalog / "manifest.json").write_text(json.dumps(manifest))
    with book.connect(tmp_path / "notes.db", create=True) as db:
        with pytest.raises(ValueError, match="reading index"):
            search(db, "arxiv", [], path=catalog, cited=True)
        with pytest.raises(ValueError, match="arXiv"):
            search(db, "pubmed", [], cited=True)
        with pytest.raises(ValueError, match="phrases"):
            search(db, "arxiv", [], path=catalog)
        locator = tmp_path / "markdown-64afbfa92b18/locator.parquet"
        locator.parent.mkdir()
        pq.write_table(pa.table({"arxiv_id": ["b", "c"]}), locator)
        with duckdb.connect(str(tmp_path / "reading.duckdb")) as index:
            index.read_parquet(str(papers)).create_view("catalog")
            index.read_parquet(str(locator)).create_view("locations")
            index.execute("""
                CREATE VIEW papers AS
                SELECT c.*, x.*, l.arxiv_id IS NOT NULL AS has_text FROM catalog c
                LEFT JOIN locations l USING (arxiv_id)
                LEFT JOIN (VALUES ('a', 42, 1, 1, 1), ('b', 1, 2, 1, 2))
                    x(id, citation_count, citation_rank, tied, list_position) ON c.arxiv_id=x.id
            """)
        book.seed(db, [question("demo")])
        book.log(db, "demo", "worker", "lead", "Check", "arxiv:a")
        top = search(db, "arxiv", [], path=catalog, cited=True)
        assert [r["ref"] for r in top["hits"]] == ["arxiv:a", "arxiv:b"]
        assert top["hits"][0]["mentioned_in"] == ["demo"]
        assert not top["hits"][0]["has_text"]
        ready = search(db, "arxiv", ["Evidence"], path=catalog, cited=True, available=True)
        assert [r["citation_rank"] for r in ready["hits"]] == [2]
        available = search(db, "arxiv", ["evidence"], path=catalog, available=True)
        assert [r["citation_count"] for r in available["hits"]] == [None, 1]
        unseen = search(db, "arxiv", ["decisions"], path=catalog, unseen=True, cited=True)
        assert [r["ref"] for r in unseen["hits"]] == ["arxiv:b"]


def test_cli_local_question(tmp_path):
    def invoke(*args):
        run = subprocess.run(
            [sys.executable, book.HERE, "--db", tmp_path / "case.db", "--json", *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(run.stdout)

    assert invoke("init", "--empty")["total"] == 0
    row = invoke(
        "add",
        "topic",
        "Correlated measurements?",
        "--by",
        "tester",
        "--kind",
        "collect",
        "--minutes",
        "20",
        "--reason",
        "Choose a model",
        "--next-step",
        "Find data",
        "--test",
        "An estimate",
        "--track",
        "math",
    )
    assert row["id"] == "topic"
    assert invoke("next", "--minutes", "20")[0]["id"] == "topic"
    assert invoke("next", "--goal", "topic")[0]["id"] == "topic"
    invoke("claim", "topic", "--by", "worker")
    invoke("note", "topic", "Evidence missing", "--by", "worker")
    invoke("release", "topic", "--by", "worker")
    assert invoke("show", "topic")["history"][-2]["body"] == "Evidence missing"


def test_candidate_links_keep_versions_and_distinct_records(tmp_path):
    from literature import matches

    f = tmp_path / "links.parquet"
    pq.write_table(
        pa.table(
            {
                "article": ["pmid:1", "pmid:1", "pmid:2"],
                "preprint": ["arxiv:3", "arxiv:4", "arxiv:5"],
                "doi": ["10.1234/a", "10.1234/a", "10.1234/b"],
                "arxiv_version": [1, 1, 1],
                "pubmed_snapshot": ["fixture"] * 3,
            }
        ),
        f,
    )
    links = matches("pmid:1", f)["candidate_links"]
    assert len(links) == 2
    assert links == matches("doi:10.1234/A", f)["candidate_links"]
    assert matches("arxiv:4", f)["candidate_links"] == [links[1]]


def finding(key):
    return {"id": key, "body": f"Checked {key}", "ref": "repo:research/README.md"}


def test_later_answers_follow_dependencies_and_preserve_reopened_work(tmp_path):
    entries = [question("child", ["parent"]), question("parent")]
    results = {e["id"]: finding(e["id"]) for e in entries}
    with book.connect(tmp_path / "test.db", create=True) as db:
        assert book.seed(db, entries) == 2
        assert book.seed(db, entries, results) == 0
        assert book.queue(db) == []
        assert all(book.item(db, k)["status"] == "resolved" for k in results)
        book.transition(db, "parent", "reopen", "reader", "New source")
        before = [book.brief(db, k) for k in results]
        assert book.seed(db, entries, results) == 0
        assert before == [book.brief(db, k) for k in results]
        assert [r["status"] for r in before] == ["blocked", "ready"]


def test_new_finding_is_only_a_note_on_an_active_investigation(tmp_path):
    keys = ["claimed", "changed", "local", "parked", "pending"]
    entries = [question(k) for k in keys[:-1]] + [question("pending", ["parked"])]
    with book.connect(tmp_path / "test.db", create=True) as db:
        book.seed(db, entries)
        book.transition(db, "claimed", "claim", "reader")
        book.log(db, "changed", "reader", "challenges", "Check dates", "pmid:42")
        book.transition(db, "local", "resolve", "reader", "Local answer", "pmid:1")
        book.transition(db, "parked", "park", "reader", "Waiting")
        before = [book.item(db, k) for k in keys]
        history = [book.brief(db, k)["history"] for k in keys]
        for _ in range(2):
            book.seed(db, entries, {k: finding(k) for k in keys})
        assert before == [book.item(db, k) for k in keys]
        for key, old in zip(keys, history, strict=True):
            notes = book.brief(db, key)["history"]
            assert notes[:-1] == old
            assert (notes[-1]["kind"], notes[-1]["body"]) == ("supports", finding(key)["body"])


def test_bad_finding_and_late_graph_conflict_rollback_every_record(tmp_path):
    root = tmp_path / "published"
    graphs = root / "graphs"
    graphs.mkdir(parents=True)
    entries = [question("old"), question("new")]
    (root / "agenda.json").write_text(json.dumps(entries))
    answers = root / "findings.json"
    with book.connect(tmp_path / "test.db", create=True) as db:
        book.seed(db, entries[:1])
        baseline = book.brief(db, "old")
        for batch in [[finding("old")] * 2, [finding("unknown")], [{"id": "old"}]]:
            answers.write_text(json.dumps(batch))
            with pytest.raises(ValueError):
                graph.load_catalog(db, root)
            assert book.brief(db, "old") == baseline
            assert len(book.queue(db)) == 1
        answers.write_text(json.dumps([finding("old")]))
        for suffix in ["a", "b"]:
            edge = dict(source="pmid:1", target="pmid:2", relation="cites", snapshot=suffix)
            (graphs / f"{suffix}.json").write_text(json.dumps(graph.document("new", [edge])))
        with pytest.raises(ValueError, match="Conflicting paper link"):
            graph.load_catalog(db, root)
        assert book.brief(db, "old") == baseline
        assert len(book.queue(db)) == 1
        assert db.execute("SELECT count(*) FROM paper_links").fetchone()[0] == 0


def test_public_agenda_and_reading_copy(tmp_path):
    from render import render

    entries, results = book.catalog()
    with book.connect(tmp_path / "lab.sqlite3", create=True) as db:
        assert book.seed(db, entries, results) == len(entries) > 0
        book.log(db, "cca.policy", "local-reviewer", "note", "private working note")
        assert book.seed(db, entries, results) == 0
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert book.item(db, "lab.challenge")["status"] == "blocked"
        assert book.item(db, "cca.policy")["status"] == "ready"
        assert {q["kind"] for q in book.queue(db)} == set(book.KINDS)
        assert book.queue(db, kind="collect", minutes=15)
        for entry in entries:
            full = book.brief(db, entry["id"])
            assert full["links"]
            expected = "answer" in entry or entry["id"] in results
            assert (full["status"] == "resolved") == expected
        # Every question is connected to the common research goal.
        connected = db.execute("""
            WITH RECURSIVE neighbors(a, b) AS (
                SELECT child, parent FROM edges UNION SELECT parent, child FROM edges
            ), reachable(id) AS (
                VALUES ('lab.challenge')
                UNION SELECT b FROM neighbors JOIN reachable ON a = id
            ) SELECT count(*) FROM reachable
        """).fetchone()[0]
        assert connected == len(entries)
        text = render()
        assert "private working note" not in text
        assert text == (book.HERE / "questions.md").read_text()
        assert text.count('<a id="') == len(entries)
        assert book.brief(db, "cca.policy")["history"][-1]["body"] == "private working note"


def test_current_step_keeps_definitions_and_private_questions_separate(tmp_path):
    entries, results = book.catalog()
    key = "cca.policy"
    with book.connect(tmp_path / "public.sqlite3", create=True) as db:
        book.seed(db, entries, results)
        original = book.item(db, key)
        brief = book.brief(db, key)
        next_steps = {row["id"]: row for row in book.queue(db, goal="lab.challenge")}
        assert {"agents.cost", key} <= next_steps.keys()
        assert next_steps[key]["next_step"] == brief["next_step"] != original["next_step"]
        assert next_steps[key]["original_step"] == original["next_step"]
        assert brief["progress_ref"] == "repo:research/early-warning/policy.md"
        assert all("seed_hash" not in row for row in [brief, *next_steps.values()])
        assert book.item(db, key) == original
        book.transition(db, key, "claim", "reviewer")
        assert "progress_ref" not in book.brief(db, key)
        book.transition(db, key, "resolve", "reviewer", "Private result", "pmid:1")
        assert book.brief(db, key)["next_step"] == original["next_step"]
    with book.connect(tmp_path / "private.sqlite3", create=True) as db:
        book.add(db, question(key), "private")
        book.seed(db, [question("agents.cost")])
        for row in book.queue(db):
            assert row["next_step"] == "Count the examples."
            assert "progress_ref" not in row


def test_public_progress_rejects_duplicates_and_completed_questions(tmp_path):
    (tmp_path / "agenda.json").write_text(json.dumps([question("work")]))
    (tmp_path / "findings.json").write_text(json.dumps([finding("work")]))
    for updates in [[finding("work")], [finding("other")], [finding("work")] * 2]:
        (tmp_path / "progress.json").write_text(json.dumps(updates))
        with pytest.raises(ValueError):
            book.current_steps(tmp_path)
    # Bad display guidance cannot turn a completed local write into an apparent failure.
    row = dict(id="work", seed_hash="a", status="ready", next_step="Check the original")
    with pytest.warns(UserWarning, match="original steps"):
        assert book.present([row], tmp_path)[0]["next_step"] == "Check the original"
    assert book.present([], tmp_path) == []


def test_public_check_requires_fresh_copy_and_graphs(tmp_path):
    from render import check, render

    page = render()
    questions, graphs, links = check(page)
    assert questions == page.count('<a id="') and graphs > 0 and links > 0
    (tmp_path / "questions.md").write_text(page)
    with pytest.raises(ValueError, match="Regenerate"):
        check("previous", tmp_path)
    with pytest.raises(ValueError, match="No public graphs"):
        check(page, tmp_path)
    (tmp_path / "graphs").mkdir()
    (tmp_path / "agenda.json").write_text(json.dumps([question("split")]))
    (tmp_path / "findings.json").write_text("[]")
    for index, targets in enumerate([(2, 3), (3, 4)]):
        edges = [
            dict(source="pmid:1", target=f"pmid:{t}", relation="cites", snapshot="example")
            for t in targets
        ]
        (tmp_path / "graphs" / f"part-{index}.json").write_text(
            json.dumps(graph.document("split", edges))
        )
    assert check(page, tmp_path) == (1, 2, 3)
