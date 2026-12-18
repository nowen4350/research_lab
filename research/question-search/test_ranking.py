"""Small invented records exercise the same join and scoring path as the real run."""

from copy import deepcopy

import duckdb
import pytest
from commitment import validate
from materials import checked
from rank import expression, predict, rankings


def test_ephemeral_search(tmp_path):
    folder = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(folder)) as db:
        db.execute("CREATE TABLE snapshot AS SELECT 'mock' AS id")
        db.execute("""CREATE TABLE articles(pmc VARCHAR,pmid INTEGER,title VARCHAR,
            abstract VARCHAR, publication_types VARCHAR[],reference_pmids INTEGER[])""")
        # Equal-length texts, one marker. The summary is uninformative about which to prefer.
        rows = [
            ("PMC1", 101, "Orbit", "blue planet", [], [106, 106, 999]),
            ("PMC2", 102, "Orbit", "blue planet", [], [106]),
            ("PMC3", 103, "Orbit", "blue planet", [], []),
            ("PMC4", 104, "Orbit", "blue planet", [], []),
            ("PMC5", 105, "Orbit", "blue planet", [], []),
            ("PMC6", 106, "Orbit", "gold marker", [], [106]),
            ("PMC7", 107, "Orbit", "blue planet", ["Published Erratum"], []),
            ("PMC8", 108, None, " ", None, []),
            ("PMC9", 109, "Duplicate", "", [], []),
            ("PMC9", 110, "Duplication", "", [], []),
            ("PMC11", 111, "No match", None, [], []),
            ("PMC12", 112, None, "No match", [], []),
            ("PMC13", 113, "Orbit", "Not eligible", [], []),
        ]
        db.executemany("INSERT INTO articles VALUES (?,?,?,?,?,?)", rows)
    ids = [str(i) for i in range(1, 13)]
    cases = {(2014, 1): ("test", "Orbit", ""), (2015, 1): ("test", "Orbit", "gold")}
    with duckdb.connect(str(folder), read_only=True) as db:
        db.execute("SET enable_external_access=false")
        result = predict(db, ids, cases)
    assert result["coverage"] == dict(
        eligible=12,
        unmatched=1,
        ambiguous=1,
        flagged=1,
        blank=1,
        indexed=8,
        title_only=1,
        abstract_only=1,
    )
    rows = result["results"]
    assert result["unavailable"] == [7, 8, 9, 10]
    validate(rows, cases, set(range(1, 13)))
    first, second = rows
    assert first["orders"]["summary"] == [1, 2, 3, 4, 5, 6]
    assert first["orders"]["question"][0] == first["orders"]["citations"][0] == 6
    assert first["orders"]["wrong"] == first["orders"]["summary"]
    assert "context" not in first["orders"] and second["orders"]["context"][0] == 6
    assert {key for key in first} == {"year", "topic", "kind", "orders"}


def test_validation_rejects_leakage():
    normal = {name: list(range(1, 6)) for name in ["summary", "question", "wrong", "citations"]}
    cases = {(2014, 1): ("test", "orbit", "")}
    eligible = set(range(1, 7))
    row = dict(year=2014, topic=1, kind="test", orders=normal)
    validate([row], cases, eligible)
    for name, values in [
        ("context", [1, 2, 3, 4, 5]),
        ("wrong", [1, 2, 3, 3, 4]),
        ("summary", [1, 2, 3, 4, 6]),
        ("citations", [1, 2, 3, 4, 999]),
    ]:
        changed = deepcopy(row)
        changed["orders"][name] = values
        with pytest.raises(ValueError):
            validate([changed], cases, eligible)
    with pytest.raises(ValueError):
        validate([], cases, eligible)


def test_boost_is_capped_and_votes_stay_inside_pool():
    hits = {1: (1.16, {"diagnosis": 0, "test": 0}), 2: (1.0, {"diagnosis": 8, "test": 0})}
    refs = {1: {2}, 2: set()}
    for i in range(3, 10):
        hits[i] = (0.5, {"diagnosis": 0, "test": 0})
        refs[i] = {2}
    refs[10] = {1}
    choices = rankings(hits, "diagnosis", refs)
    assert all(order[0] == 1 for order in choices.values())
    assert all(10 not in order for order in choices.values())


def test_no_silent_source_changes(tmp_path):
    (tmp_path / "test.txt").write_text("different version")
    with pytest.raises(ValueError, match="Input mismatch"):
        checked(tmp_path, {"test.txt": "f" * 64}, fetch=True)
    assert expression("The case, CASE and orbit 123") == '"case" OR "orbit"'
    with pytest.raises(ValueError, match="Empty"):
        expression("The 1")
