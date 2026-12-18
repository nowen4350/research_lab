"""Synthetic cases for exact award matches, delayed links and missing outcomes."""

from decimal import Decimal

import duckdb
import grant_study
import pytest

from data.funding import catalog


@pytest.fixture
def db():
    with catalog.connect() as db:
        db.execute("""
            CREATE TABLE projects AS SELECT * FROM (VALUES
                ('A',1,'1',100), ('B',2,'1',200), ('C',3,'1',150),
                ('D',4,'1',25), ('E',5,'1',0), ('F',6,'1',45),
                ('Other',7,'1',50), ('Absent',8,'1',10), ('A',9,'3',10)
            ) p(project,application_id,application_type,total_cost);
            ALTER TABLE projects ADD COLUMN activity VARCHAR DEFAULT 'R01';
            ALTER TABLE projects ADD COLUMN fy INT DEFAULT 2016;
            ALTER TABLE projects ADD COLUMN subproject VARCHAR DEFAULT NULL;
            CREATE TABLE actions AS SELECT * FROM (VALUES
                ('A','075','7529',10, 100), ('A','075','7529',11,-5),
                ('B','075','7529',12,200), ('C','075','7529',13,150),
                ('D','075','7529',14,25), ('E','075','7529',15,0),
                ('F','075','7529',16,45), ('Other','075','7528',17,50),
                ('B','049','4900',18,9999)
            ) a(fain,agency,subagency,transaction_id,obligation);
            ALTER TABLE actions ADD COLUMN fy INT DEFAULT 2016;
            ALTER TABLE actions ADD COLUMN award_id VARCHAR;
            UPDATE actions SET award_id=fain || '_' || agency;
            CREATE TABLE links AS SELECT * FROM (VALUES
                ('A',1),('A',1),('Outside',1),('A',2),('B',1),('C',3),
                ('C',4),('D',5),('D',6),('F',7),('Absent',1)
            ) p(project,pmid);
        """)
        yield db


YEARS = b"1\t2017\n2\t2020\n3\t2016\n4\t2021\n5\t2015\n6\t2025\n"


def test_no_link_is_retained_and_money_is_counted_once(db):
    grant_study.cohort(db, 2016)
    result = grant_study.measure(db, YEARS)
    assert result["coverage"] == {"new_projects": 8, "nih": 6, "other_hhs": 1, "unmatched": 1}
    first, middle, last = result["windows"]
    assert [row["no_link"] for row in result["windows"]] == [4, 3, 2]
    assert first["unresolved"] == 1 and last["unresolved"] == 1
    assert (first["same_year_only"], result["timing"]["no2_including_award_year"]) == (1, 3)
    assert result["timing"]["delayed"] == 1
    assert result["timing"]["delayed_including_award_year"] == 0
    assert (middle["pairs"], middle["papers"], middle["shared"]) == (4, 3, 1)
    # A and B each get 1/4. Outside and Absent still count in that paper's denominator.
    assert middle["fractional_credit"] == 2.50
    assert (middle["net_all"], middle["net_linked"], middle["repeated_net_if_joined"]) == (
        515,
        445,
        540,
    )
    assert result["money"]["negative_actions"] == 1
    assert result["money"]["with_supplements"] == 1
    assert result["papers"]["raw_links"] == result["papers"]["pairs"] + 1
    assert result["papers"]["no_links_any_file"] == 1
    assert grant_study.money_string(Decimal("10.00")) == "10.00"


@pytest.mark.parametrize(
    "corruption",
    [
        "INSERT INTO actions SELECT * FROM actions WHERE transaction_id=10",
        "UPDATE actions SET award_id='different' WHERE transaction_id=11",
        "UPDATE actions SET obligation=NULL WHERE transaction_id=10",
        "INSERT INTO projects SELECT * FROM projects WHERE application_id=1",
        "DELETE FROM links",
    ],
)
def test_ambiguous_or_empty_input_stops_before_scoring(db, corruption):
    db.execute(corruption)
    with pytest.raises(ValueError, match="ambiguous"):
        grant_study.cohort(db, 2016)


@pytest.mark.parametrize("extra", [b"1\t2021\n", b"7777\t2022\n"])
def test_year_table_must_match_its_papers(db, extra):
    grant_study.cohort(db, 2016)
    with pytest.raises(ValueError, match="duplicate|Unrelated"):
        grant_study.measure(db, YEARS + extra)


def test_exact_lookup_only_keeps_linked_pmids_in_sorted_order(db, tmp_path):
    grant_study.cohort(db, 2016)
    path = tmp_path / "other's snapshot.duckdb"
    with duckdb.connect(str(path)) as pubmed:
        pubmed.execute("""
            CREATE TABLE snapshot AS SELECT 'demo' AS id;
            CREATE TABLE articles AS SELECT * FROM (VALUES
                (10,2000), (2,NULL), (1,2017)) p(pmid,year);
        """)
    tag, raw = grant_study.lookup(db, path)
    assert (tag, raw) == ("demo", b"1\t2017\n2\t\n")
    result = grant_study.measure(db, raw)
    assert result["papers"]["undated"] == 6
    assert result["papers"]["missing_pmid"] == 5
    assert result["windows"][0]["linked"] == 2
