"""Run the published research SQL against the same XML demo as the quick start."""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from warehouse import demo, literature, native, snapshot, storage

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
