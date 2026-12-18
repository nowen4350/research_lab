"""Synthetic cases for exact award matches, delayed links and missing outcomes."""

from decimal import Decimal

import duckdb
import funding_amounts
import grant_study
import grant_trail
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


@pytest.mark.parametrize("adjacent", ["one", "same_sum", "other_id", "other_agency", "outside"])
def test_amount_comparison_uses_the_same_award_and_retains_the_original_gap(db, adjacent):
    db.execute("""
        ALTER TABLE actions ADD COLUMN recipient_uei VARCHAR DEFAULT 'org';
        ALTER TABLE actions ADD COLUMN action_type VARCHAR DEFAULT 'A';
        INSERT INTO projects VALUES ('B',10,'7',30,'R01',2016,NULL);
        CREATE TABLE adjacent AS SELECT 'A' AS fain, '075' AS agency, '7529' AS subagency,
                   2017 AS fy, 'A_075' AS award_id, 15 AS obligation, 'org' AS recipient_uei
    """)
    if adjacent == "same_sum":
        db.execute("UPDATE adjacent SET obligation = 11")
        db.execute("INSERT INTO adjacent SELECT * REPLACE (4 AS obligation) FROM adjacent")
    elif adjacent == "other_id":
        db.execute("UPDATE adjacent SET award_id='other'")
    elif adjacent == "other_agency":
        db.execute("UPDATE adjacent SET subagency='7528'")
    elif adjacent == "outside":
        db.execute("UPDATE adjacent SET fy=2018")
    grant_study.cohort(db, 2016)
    ref = grant_study.measure(db, YEARS)
    result = funding_amounts.summarize(db, ref)
    totals, flags = result["totals"], result["flags_among_gaps"]
    assert totals["gaps"] == 2 and totals["signed"] == -45 and totals["lower"] == 2
    assert flags["new_transfer_absolute"] == 30 and flags["previous_year"] == 0
    assert flags["following_year"] == int(adjacent not in {"outside", "other_agency"})
    assert flags["other_award_id"] == int(adjacent == "other_id")
    assert flags["single_action_offset"] == int(adjacent == "one")
    assert flags["same_recipient_offset"] == int(adjacent == "one")
    assert flags["adjacent_total_offset"] == int(adjacent in {"one", "same_sum"})


def test_need_both_complete_neighboring_years():
    item = {"bytes": 1, "md5": "a" * 32, "sha256": "0" * 64}
    files = {"FY2015_All_Assistance_Full_20261201.zip": item}
    lock = {"format": 1, "sources": files}
    with pytest.raises(ValueError, match="both sides"):
        funding_amounts.nearby(lock, 2016)
    files["FY2017_075_Assistance_Full_20261201.zip"] = item
    with pytest.raises(ValueError, match="both sides"):
        funding_amounts.nearby(lock, 2016)


def test_trail_keeps_unmatched_projects_and_counts_each_action_once(db):
    indexed = grant_trail.trace(db, 1)
    assert [(r["fain"], r["net"], r["matches"]) for r in indexed] == [
        ("A", 95, 1),
        ("Absent", None, 0),
        ("B", 200, 1),
        ("Outside", None, 0),
    ]
    assert indexed[0]["decreases"] == 1 and indexed[0]["actions"] == 2


def test_trail_uses_the_reviewed_award_id_for_other_agencies(db):
    db.execute("UPDATE actions SET award_id = 'ASST_NON_B_049' WHERE agency = '049'")
    reviewed = {
        "pmid": "77",
        "links": [{"award": "ASST_NON_B_049", "fain": "B", "evidence": ["A", "B", "B"]}],
    }
    [result] = grant_trail.trace(db, 77, reviewed)
    assert result["evidence"] == "A, B" and result["net"] == 9999
    assert not result["in_link_files"]


def test_ambiguous_trail_displays_candidates_separately(db):
    db.execute("UPDATE actions SET award_id='other' WHERE transaction_id=11")
    result = grant_trail.trace(db, 1)
    assert [r["matches"] for r in result if r["fain"] == "A"] == [2, 2]


def test_duplicate_movements_block_trail(db):
    db.execute("INSERT INTO actions SELECT * FROM actions WHERE transaction_id=10")
    with pytest.raises(ValueError, match="Repeated"):
        grant_trail.trace(db, 1)
