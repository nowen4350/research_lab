"""A saved population must not silently follow an edited search."""

import json

import duckdb
import pytest

from data import marts
from data.marts import digest, read_lock
from data.marts.build import Node, build
from research import queries


def test_all_saved_pubmed_queries_have_pinned_inputs_and_full_references():
    count = 0
    for study in queries.SOURCES:
        directory = queries.HERE / study
        plan = queries.bindings(study)
        registered = set().union(
            *(json.loads(p.read_bytes()) for p in directory.glob("queries-v*.json"))
        )
        assert registered == {p.name for p in directory.glob("*.sql")}
        for file, entry in plan.items():
            assert queries.registered(directory / file, entry)
            assert read_lock(entry["mart"])["nodes"]
            assert entry["rows"] > 0 and len(entry["sha256"]) == 64
            count += 1
    assert count >= 17


def test_new_study_can_select_two_populations_without_changing_the_default(tmp_path, monkeypatch):
    monkeypatch.setattr(queries, "HERE", tmp_path)
    monkeypatch.setattr(marts, "LOCKS", tmp_path)
    study = tmp_path / "history"
    study.mkdir()
    path = study / "count.sql"
    path.write_text("SELECT count(*) AS n FROM records")

    def local(db, source, inputs):
        db.execute("SET VARIABLE rows = ?", [inputs["size"]])

    for version, size in [("v1", 20), ("v2", 30)]:
        name = f"history-{version}"
        sql = "CREATE TABLE output.records AS SELECT * FROM range(getvariable('rows'))"
        spec = build(name, tmp_path, tmp_path, [Node("example", sql, {"size": size}, local)], {})
        marts.lock_path(name).write_text(json.dumps(spec))
        with marts.connect() as db:
            output = queries.signature(db, f"SELECT {size}::BIGINT AS n")
        entry = {"mart": name, "sql_sha256": digest(path.read_bytes()), **output}
        (study / queries.plan_file(version)).write_text(json.dumps({path.name: entry}))
    queries.check(tmp_path, "v2")
    queries.check(tmp_path)
    assert queries.bindings("history")[path.name]["mart"] == "history-v1"
    with pytest.raises(ValueError, match="No registered"):
        queries.check(tmp_path, "v3")
    with pytest.raises(ValueError, match="version"):
        queries.plan_file("latest")


def test_query_change_requires_a_new_population_decision(tmp_path, monkeypatch):
    monkeypatch.setattr(queries, "HERE", tmp_path)
    study = tmp_path / "statistical-checks"
    study.mkdir()
    path = study / "query.sql"
    path.write_text("SELECT count(*) FROM studies WHERE citing_pmids >= 100")
    plan = {path.name: {"mart": "cited-v1", "sql_sha256": digest(path.read_bytes())}}
    (study / "queries-v1.json").write_text(json.dumps(plan))
    path.write_text("SELECT count(*) FROM studies")
    with pytest.raises(ValueError, match="population"):
        queries.run(tmp_path, path)
    other = study / "new.sql"
    other.write_text("SELECT 1")
    with pytest.raises(ValueError, match="registered"):
        queries.run(tmp_path, other)


def test_reference_is_read_only_and_counts_duplicate_results(tmp_path, monkeypatch):
    monkeypatch.setattr(queries, "HERE", tmp_path)
    study = tmp_path / "statistical-checks"
    study.mkdir()
    (tmp_path / "native").mkdir()
    with duckdb.connect(tmp_path / "native/full.duckdb") as db:
        db.execute("CREATE TABLE studies AS SELECT * FROM (VALUES (2), (1), (2)) AS s(n)")
    plan = {}
    for file, suffix in [
        ("asc.sql", "ORDER BY n"),
        ("desc.sql", "ORDER BY n DESC"),
        ("unique.sql", "GROUP BY n"),
    ]:
        (study / file).write_text(f"SELECT n FROM studies {suffix}")
        plan[file] = {"mart": "stats-v1"}
    (study / "queries-v1.json").write_text(json.dumps(plan))
    refs = queries.reference(study.name, tmp_path)
    assert refs["asc.sql"]["sha256"] == refs["desc.sql"]["sha256"]
    assert refs["asc.sql"]["sha256"] != refs["unique.sql"]["sha256"]
    assert refs["desc.sql"]["rows"] == 3
    (study / "asc.sql").write_text("DELETE FROM studies")
    with pytest.raises(ValueError, match="single SELECT"):
        queries.reference(study.name, tmp_path)
