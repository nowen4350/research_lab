"""Local-only checks of cache identity, immutability and SQL portability."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from graphlib import CycleError
from shutil import copyfile
from threading import Barrier

import duckdb
import pytest

from data import marts
from data.marts import query
from data.marts.build import Node, build, plan


def bind(db, source, inputs):
    db.execute("SET VARIABLE amount = ?", [inputs.get("amount", 1)])


BASE = Node("base", "CREATE TABLE output.raw AS SELECT getvariable('amount') AS x", {}, bind)
TOTAL = Node(
    "total", "CREATE TABLE output.sums AS SELECT sum(x) AS n FROM base.raw", {}, bind, ("base",)
)
OTHER = Node("other", "CREATE TABLE output.years AS SELECT 2025 AS y", {}, bind)


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(marts, "LOCKS", tmp_path)
    return tmp_path / "reader's copy"


def draft(root, name="example-v1", nodes=(TOTAL, OTHER, BASE)):
    spec = build(name, root, root / "source", nodes, {"test_year": 2025})
    marts.lock_path(name).write_text(json.dumps(spec))
    return spec


def test_warm_build_relocated_read_only_query_and_file_list(root, tmp_path, capfd):
    spec = draft(root)
    required = list(marts.files(spec["name"]))
    assert len(set(required)) == 6
    other = tmp_path / "offline"
    for item in required:
        (other / item).parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / item, other / item)
    before = [(other / f).stat().st_mtime_ns for f in required]
    assert (
        build(spec["name"], other, None, [OTHER, BASE, TOTAL], spec["variables"], expected=spec)
        == spec
    )
    with marts.open_mart(spec["name"], other, deep=True) as db:
        query(db, "WITH years AS (SELECT * FROM years) SELECT y, n FROM years, sums")
        assert "2025" in capfd.readouterr().out
        assert db.sql("SELECT * FROM raw WHERE getvariable('test_year')=2025").fetchall() == [(1,)]
        with pytest.raises(duckdb.Error):
            db.execute("DELETE FROM base.raw")
        with pytest.raises(duckdb.Error):
            db.execute("SELECT * FROM read_csv('missing.csv')")
        with pytest.raises(duckdb.Error):
            db.execute("SET enable_external_access=true")
        db.execute("CREATE TEMP TABLE sample AS SELECT * FROM raw")
    assert before == [(other / f).stat().st_mtime_ns for f in required]


def test_source_change_rebuilds_descendants_while_older_version_remains_readable(root):
    first = draft(root)
    revised = replace(BASE, inputs={"amount": 7})
    second = draft(root, "example-v2", (TOTAL, OTHER, revised))
    assert second["nodes"]["other"] == first["nodes"]["other"]
    assert second["nodes"]["total"]["key"] != first["nodes"]["total"]["key"]
    assert len(list(root.glob("objects/*/data.duckdb"))) == 5
    for name, result in [("example-v1", 1), ("example-v2", 7)]:
        with marts.open_mart(name, root) as db:
            assert db.sql("SELECT n FROM sums").fetchall() == [(result,)]


def test_different_self_contained_loader_changes_the_key():
    def revised(db, source, inputs):
        db.execute("SET VARIABLE amount = 3")

    assert plan([BASE]) != plan([replace(BASE, bind=revised)])


def test_concurrent_builders_publish_one_complete_object(root):
    ready = Barrier(2)

    def wait_for_peer(db, source, inputs):
        ready.wait(timeout=10)
        bind(db, source, inputs)

    node = replace(BASE, bind=wait_for_peer)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(build, "test-v1", root, root, [node], {}) for _ in range(2)]
        first, second = [job.result(timeout=20) for job in jobs]
    assert first == second
    [folder] = list((root / "objects").iterdir())
    assert marts.checked(folder, expected=first["nodes"]["base"])


def test_sql_change_preserves_siblings_and_rejects_reusing_published_name(root):
    v1 = draft(root)
    changed = replace(TOTAL, sql=TOTAL.sql.replace("sum(x)", "sum(x)+1"))
    with pytest.raises(ValueError, match="Recipe changed"):
        build(v1["name"], root, root, [changed, BASE, OTHER], v1["variables"], expected=v1)
    assert len(list(root.glob("objects/*"))) == 3
    v2 = draft(root, "example-v2", (changed, OTHER, BASE))
    assert [k for k in v1["nodes"] if v1["nodes"][k] != v2["nodes"][k]] == ["total"]


@pytest.mark.parametrize("wrong", ["file", "receipt", "wal", "parent", "missing"])
def test_corruption_stops_queries_without_fallback(root, wrong):
    spec = draft(root)
    folder = marts.location(root, spec["nodes"]["base"]["key"])
    if wrong == "file":
        f = folder / "data.duckdb"
        f.chmod(0o600)
        f.write_bytes(b"changed")
    elif wrong == "wal":
        (folder / "data.duckdb.wal").touch()
    elif wrong == "receipt":
        other = marts.location(root, spec["nodes"]["other"]["key"])
        copyfile(other / "receipt.json", folder / "receipt.json")
    elif wrong == "parent":
        spec["nodes"]["total"]["parents"]["base"] = spec["nodes"]["other"]["key"]
        marts.lock_path(spec["name"]).write_text(json.dumps(spec))
    else:
        (folder / "receipt.json").unlink()
    with pytest.raises((ValueError, FileNotFoundError)), marts.open_mart(spec["name"], root):
        pytest.fail("Opened an incomplete or mismatched version")


def test_cold_mismatch_and_incomplete_build_never_published(root, tmp_path):
    spec = draft(root, nodes=[BASE])
    spec["nodes"]["base"]["tables"]["raw"]["rows"] += 1
    other = tmp_path / "new"
    with pytest.raises(ValueError, match="Supply"):
        build(spec["name"], other, None, [BASE], spec["variables"], expected=spec)
    with pytest.raises(ValueError, match="pinned tables"):
        build(spec["name"], other, root, [BASE], spec["variables"], expected=spec)
    assert not list((other / "objects").iterdir())


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE output.empty AS SELECT 5 WHERE false",
        "CREATE VIEW output.live AS SELECT 5",
        "CREATE TABLE output.raw AS SELECT 5; SELECT * FROM absent",
        "SELECT 1",
    ],
)
def test_refuse_empty_external_or_partial_objects(root, sql):
    with pytest.raises((ValueError, duckdb.Error)):
        draft(root, nodes=[replace(BASE, sql=sql)])
    assert not list((root / "objects").iterdir())


@pytest.mark.parametrize(
    "nodes",
    [
        [],
        [TOTAL],
        [BASE, BASE],
        [replace(BASE, name="output")],
        [replace(BASE, name="Bad name")],
        [replace(BASE, parents=("total",)), TOTAL],
    ],
)
def test_invalid_graph(nodes):
    with pytest.raises((ValueError, CycleError)):
        plan(nodes)


def test_undeclared_dependency_and_ambiguous_columns(root):
    with pytest.raises(duckdb.Error):
        draft(root, nodes=[BASE, replace(TOTAL, parents=())])
    with pytest.raises(ValueError, match="Ambiguous"):
        draft(root, nodes=[BASE, replace(BASE, name="another")])


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "DELETE FROM t",
        "CREATE TABLE t AS SELECT 1",
        "SELECT 1; SELECT 2",
        "COPY (SELECT 1) TO 'file'",
    ],
)
def test_cli_requires_one_query(bad):
    with marts.connect() as db, pytest.raises(ValueError, match="single"):
        query(db, bad)


def test_checksum_stable_to_reordering_but_sensitive_to_type_multiplicity_and_nulls():
    with marts.connect() as db:

        def signature(values):
            db.execute(f"CREATE OR REPLACE TABLE t AS SELECT * FROM (VALUES {values}) t(x)")
            return marts.contents(db, "memory")["t"]

        original = signature("(1),(1),(NULL),(2)")
        assert signature("(2),(NULL),(1),(1)") == original
        for different in [
            "(1),(2),(NULL),(2)",
            "(1),(1),(2)",
            "(1),(1),(0),(2)",
            "(1::BIGINT),(1),(NULL),(2)",
        ]:
            assert signature(different) != original


def test_all_locks_self_consistent_and_only_public_metadata():
    versions = sorted(marts.LOCKS.glob("*.json"))
    assert {"stats-v1", "biliary-v1", "r01-2016-v1", "r01-2019-v1"} <= {f.stem for f in versions}
    for path in versions:
        spec = marts.read_lock(path.stem)
        assert len(list(marts.files(path.stem))) == 2 * len(spec["nodes"])
        for item in spec["nodes"].values():
            for table in item["tables"].values():
                assert table["rows"] > 0
                assert set(table) == {"rows", "columns", "sha256"}


def current_locks():
    # Historical recipes run from their pinned Git trees.
    latest = {}
    for path in sorted(marts.LOCKS.glob("*.json")):
        family, version = path.stem.rsplit("-v", 1)
        if family not in latest or int(version) > latest[family][0]:
            latest[family] = (int(version), path)
    return [p for _, p in latest.values()]


@pytest.mark.parametrize("path", current_locks(), ids=lambda p: p.stem)
def test_current_recipes_can_rebuild_pinned_marts(path):
    """Recompute loader, SQL and upstream keys before a full private rebuild."""
    from data.marts.__main__ import recipes

    spec = marts.read_lock(path.stem)
    nodes, variables = recipes(path.stem, spec)
    assert variables == spec["variables"]
    assert plan(nodes) == {
        name: {key: value for key, value in node.items() if key != "tables"}
        for name, node in spec["nodes"].items()
    }
