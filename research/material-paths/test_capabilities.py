import duckdb
import pytest
from capabilities import build, site_edges, summary


def test_separate_evidence():
    claims = [
        dict(
            company="Boeing",
            scope="One",
            product="A",
            ordered_steps=["robotic drilling"],
            source="https://example.com/a",
            destination="Two",
        ),
        dict(
            company="Boeing",
            scope="Two",
            product="B",
            ordered_steps=["forming", "testing"],
            source="https://example.com/b",
            input="A",
        ),
        dict(
            company="Other",
            scope="Two",
            product="C",
            ordered_steps=["forming"],
            source="https://example.com/c",
            input="A",
        ),
    ]
    rows = [
        ("The Boeing Company", "1", "Drilling platform", "E21B"),
        ("Subsidiary of The Boeing Company", "2", "Drill bit", "E21B"),
    ]
    with duckdb.connect() as db:
        build(db, rows, claims)
        result = summary(db)
        assert result["reviewed"][0]["mentions"] == 1
        assert [r["output"] for r in result["links"]] == ["B"]
        assert db.sql("SELECT count(*) FROM site_edges WHERE relation='precedes'").fetchall() == [
            (1,)
        ]
        assert result["graph"][0]["operations"] == 4
        assert db.sql("SELECT count(*) FROM filing_topics").fetchall() == [(2,)]


def test_no_unattributed_operations():
    claim = dict(company="X", scope="Y", product="Z", source="", ordered_steps=["forming"])
    with pytest.raises(ValueError):
        site_edges([claim])
