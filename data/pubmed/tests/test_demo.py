"""Run the published research SQL against the same XML demo as the quick start."""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import summary_tables as tables
from warehouse import demo, literature, native, snapshot, storage

from data import marts
from data.marts.build import build
from data.pubmed import marts as pubmed

LAB = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    target = tmp_path_factory.mktemp("example") / "reader's copy"
    demo.build(target)
    return target


def test_demo_preserves_inputs_and_stays_local(root):
    manifest = snapshot.current(root, "full")
    assert manifest["synthetic"]
    with pytest.raises(FileExistsError):
        demo.build(root)
    store = Mock()
    with pytest.raises(ValueError, match="local only"):
        storage.publish(root, "full", store)
    assert not store.mock_calls
    with native.open_local(root, "full") as db:
        assert db.sql("SELECT pmid FROM articles ORDER BY pmid").fetchall() == [(1,), (3,), (4,)]
        assert db.sql("SELECT pmid, citing_pmids FROM studies ORDER BY pmid").fetchall() == [
            (1, 2),
            (3, 0),
        ]
        assert db.sql("SELECT pmid, signal FROM reported_intervals ORDER BY pmid").fetchall() == [
            (1, "check p-value"),
            (3, None),
        ]


@pytest.mark.parametrize(
    "folder,scope",
    [("statistical-checks", "full"), ("cholangiocarcinoma", literature.TOPIC)],
)
def test_research_sql(root, folder, scope):
    scripts = sorted((LAB / "research" / folder).glob("*.sql"))
    assert scripts, f"No queries in {folder}"
    with native.open_local(root, scope) as db:
        assert db.sql("SELECT credit FROM snapshot").fetchall()[0][0].startswith("Synthetic")
        results = {script.stem: db.sql(script.read_text()).fetchall() for script in scripts}
    if scope == "full":
        assert results["citation_rank"] == [(1, 2015, 2, 1, 1, 100.0)]
        assert results["interval_counts"] == [("all screened", 2, 2, 2, 1, 1, 1, 0, 0, 1)]
    else:
        assert results["cca_fractions"] == [(3, 2018, "broader", 5, 20, "20", 25.0, 5.0)]
        assert results["timeline"] == [
            (2015, 2019, "broader", 1, 1, 1, 0, 0),
            (2015, 2019, "direct", 1, 1, 1, 0, 0),
        ]


def test_summary_tables_check_both_read_only_databases(root):
    files = [native.path(root, scope) for scope in ("full", literature.TOPIC)]
    before = [(f.stat().st_size, f.stat().st_mtime_ns) for f in files]
    scripts = tables.queries()
    # The demo's last abstract is from 2018. It cannot replay a 2025 analysis.
    with pytest.raises(ValueError, match="scope_sensitivity"):
        tables.collect(root, scripts)
    scripts[tables.CCA]["scope_sensitivity"] = "SELECT count(*) AS n FROM articles WHERE year=2025"
    data = tables.collect(root, scripts, reparse=True)
    assert data[tables.CCA]["scope_sensitivity"] == [{"n": 0}]
    assert data[tables.CHECKS]["interval_counts"][0]["pairs"] == 2
    assert data[tables.CCA]["cca_methods"][0]["abstracts"] == 1
    with pytest.raises(ValueError, match="Snapshot"):
        tables.verify(data)
    scripts[tables.CCA]["timeline"] = "SELECT 1 WHERE FALSE"
    with pytest.raises(ValueError, match="row count"):
        tables.collect(root, scripts)
    assert before == [(f.stat().st_size, f.stat().st_mtime_ns) for f in files]


def test_marts_reproduce_the_same_sql_on_the_xml_fixture(root, tmp_path, monkeypatch):
    monkeypatch.setattr(marts, "LOCKS", tmp_path)
    for topic in ("stats", "biliary"):
        name = f"{topic}-v1"
        nodes, variables = pubmed.recipes(topic, root, None)
        spec = build(name, tmp_path, root, nodes, variables)
        marts.lock_path(name).write_text(json.dumps(spec))
    scripts = tables.queries()
    scripts[tables.CCA]["scope_sensitivity"] = "SELECT count(*) AS n FROM articles WHERE year=2025"
    local = tables.collect(tmp_path, scripts, marts=True)
    original = tables.collect(root, scripts)
    # Both synthetic cohorts contain one abstract. The SQL orders only by count.
    for result in (local, original):
        result[tables.CCA]["cca_methods"].sort(key=lambda r: (-r["abstracts"], r["matching"]))
    assert local == original
    with pytest.raises(ValueError, match="full study texts"):
        tables.collect(tmp_path, scripts, marts=True, reparse=True)


def test_reparse_checks_duplicates_and_digest_checks_denominators(root):
    with native.open_local(root, "full") as db:
        assert tables.check_parser(db) == 2
        digest = tables.screen_digest(db)
        db.execute("CREATE TEMP TABLE reported_intervals AS SELECT * FROM main.reported_intervals")
        db.execute("DELETE FROM reported_intervals WHERE pmid=1")
        db.execute("INSERT INTO reported_intervals SELECT * FROM reported_intervals")
        assert tables.screen_digest(db) != digest
        with pytest.raises(ValueError, match="1 missing and 1 extra"):
            tables.check_parser(db)


def test_query_wrapper_runs_from_a_different_directory(root):
    result = subprocess.run(
        [LAB / "data/pubmed/sql", "--cca"],
        env={"PYTHON": sys.executable, "PATH": os.environ["PATH"], "PUBMED_ROOT": str(root)},
        input="SELECT count(*) AS example_hits FROM articles",
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    assert "example_hits" in result.stdout and "Synthetic" in result.stderr
