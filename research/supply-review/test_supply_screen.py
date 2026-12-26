from copy import deepcopy
from zipfile import ZipFile

import duckdb
import pytest
from annual_scan import validate
from budget import decisions, validate_budget
from chain_views import sql
from follow import profile, queue
from ledger_inputs import HERE, read, verify
from review_graph import adjacent
from supply_collect import collect, endpoints


def test_frozen_review_budget():
    data = read(HERE / "budget-results.json")
    lock = read(HERE / "budget-lock.json")
    assert validate_budget(lock, data) == {"repeat": 53, "few": 0, "fraction": 31, "volume": 5}
    partial = deepcopy(data["2023"]["full"]["rules"])
    partial["repeat"]["budget"] = 99
    assert set(decisions(partial).values()) == {"open"}
    data["2023"]["full"]["rules"]["few"]["absent"] = 0
    with pytest.raises(ValueError, match="coverage"):
        validate_budget(lock, data)


def test_four_input_intake_never_replaces_snapshot(tmp_path):
    urls = endpoints(2026, "202610", "20261206")
    assert set(urls) == {"prime.zip", "IMDB2610.ZIP", "IMDB2510.ZIP"}
    assert urls["prime.zip"] == read(HERE / "inputs.json")["contracts26.zip"]["url"]
    for name in (*urls, "sub.zip"):
        with ZipFile(tmp_path / name, "w") as z:
            z.writestr("one.csv", 'a,b\n1,"a\nb"\n')
            z.writestr("two.csv", "a,b\n2,b\n")
    collect(tmp_path, 2026, "202610", history=True)
    manifest = read(tmp_path / "snapshot.json")
    assert validate(manifest) == (2026, ["202510", "202610"])
    assert manifest["files"]["prime.zip"]["rows"] == 2 and manifest["history"]
    with pytest.raises(FileExistsError):
        collect(tmp_path, 2026, "202610")
    with pytest.raises(ValueError, match="input"):
        (tmp_path / "sub.zip").write_bytes(b"changed")
        verify(tmp_path / "sub.zip", manifest["files"]["sub.zip"])
    manifest["files"]["prime.zip"]["rows"] = 0
    with pytest.raises(ValueError, match="row count"):
        validate(manifest)
    del manifest["files"]["IMDB2610.ZIP"]
    with pytest.raises(ValueError, match="four"):
        validate(manifest)


@pytest.mark.parametrize(
    "year,through,release",
    [
        (2026, "202612", "20260164"),
        (2026, "202510", None),
        (2025, "202412", None),
        (2026, "202613", None),
        (2025, "202512", None),
        (2026, "202610", "../../file"),
    ],
)
def test_bad_snapshot_windows(year, through, release):
    with pytest.raises(ValueError):
        endpoints(year, through, release)


def test_counts_once_per_competition_and_incomplete_links():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TEMP TABLE current_actions(award VARCHAR,uei VARCHAR DEFAULT 'A11111111111',
           psc VARCHAR DEFAULT '0102',industry VARCHAR DEFAULT '311111',
           signed_day DATE DEFAULT '2026-01-01',modification VARCHAR DEFAULT '0',
           obligation INT DEFAULT 1,vehicle VARCHAR,vehicle_agency VARCHAR DEFAULT '9700',
           offers VARCHAR,office VARCHAR,solicitation VARCHAR,action_id VARCHAR,
           form VARCHAR,origin VARCHAR,owner VARCHAR,size_class VARCHAR);
        INSERT INTO current_actions(award,vehicle) VALUES ('x','A'),('y','A'),
         ('z','B'),('p','C'),('q','D'),('r','E'),('s','F'),('t','G'),('u','H');
        CREATE TEMP TABLE vehicle_history AS SELECT * FROM current_actions WHERE false;
        INSERT INTO vehicle_history(award,offers,uei,psc,industry,modification,signed_day)
        SELECT 'CONT_IDV_'||code||'_'||agency,n,firm,category,'311111',m,d::DATE
        FROM (VALUES
          ('A','9700','5','A11111111111','0102','0','2025-01-01'),
          ('A','9700','1','A11111111111','0102','1','2026-01-01'),
          ('B','9700','1','A11111111111','0102','0','2026-01-01'),
          ('C','9700','1','A11111111111','0202','0','2025-01-01'),
          ('D','9700','3','A11111111111','0102','0','2026-03-01'),
          ('E','9700','1','B11111111111','0102','0','2025-01-01'),
          ('F','9700','1','A11111111111','0102','0','2025-01-01'),
          ('F','9700','1','A11111111111','0102','0','2025-01-01'),
          ('G','9700','0','A11111111111','0102','0','2025-01-01'),
          ('H','9999','1','A11111111111','0102','0','2025-01-01')
        ) AS t(code,agency,n,firm,category,m,d);
        """)
        sql(db, "build")
        db.execute("CREATE TEMP VIEW pair_review AS FROM history")
        db.execute("CREATE VIEW agreement_bases AS FROM vehicle_history")
        sql(db, "agreements")
        assert db.execute(
            "SELECT referenced,one_base,multi_base,explained FROM vehicle_review"
        ).fetchone() == (8, 1, 1, 3)
        assert dict(db.execute("SELECT award,result FROM traced").fetchall()) == {
            "x": "multiple",
            "y": "multiple",
            "z": "one",
            "p": "classification differs",
            "q": "timing discrepancy",
            "r": "recipient discrepancy",
            "s": "multiple bases",
            "t": "no count",
            "u": "no base in window",
        }


def test_waiver_title_never_matches_a_contract():
    with duckdb.connect() as db:
        db.execute("""
           CREATE TEMP TABLE current_actions AS
             SELECT * FROM (VALUES
             ('CONT_IDV_A111111111_9700','X',DATE '2026-01-01','0','9999','311111',NULL),
             ('CONT_IDV_A111111111_9700','X',DATE '2026-01-01','1','9999','311111',NULL),
             ('CONT_IDV_B111111111_9700','Y',DATE '2026-01-01','0','9999','311111','Q111111111')
             ) AS a(award,uei,signed_day,modification,psc,industry,solicitation);
           CREATE TEMP TABLE waivers AS SELECT * FROM (VALUES
             ('a','A111111111',NULL,'9999','311111',DATE '2026-01-01'),
             ('b','A111111111',NULL,'9899','311111',DATE '2026-01-01'),
             ('c',NULL,'Q111111111','9999','311111',NULL),
             ('d',NULL,NULL,'9999','311111',DATE '2026-01-01')
           ) AS w(waiver,piid,solicitation,psc,industry,signed)
        """)
        sql(db, "waivers")
        assert db.execute("""SELECT waiver FROM waiver_links WHERE
             same_pair AND same_day AND via='instrument'""").fetchall() == [("a",)]
        assert db.execute("""SELECT waiver FROM waiver_links WHERE
             via='solicitation' AND NOT same_day""").fetchall() == [("c",)]
        assert db.execute("SELECT count(*) FROM waiver_links WHERE waiver='d'").fetchone() == (0,)


def test_evidence_direction_occurrences_and_limits():
    with duckdb.connect() as db:
        db.execute("""CREATE TABLE edges AS SELECT * FROM (VALUES
          ('award:x','mentions','material:Tin','action:r'),
          ('material:Tin','national series only','hts:1','forms:Tin')
        ) AS x(src,relation,dst,evidence)""")
        one = adjacent(db, "material:Tin", 1)
        assert one[0]["matches"] == 2 and one[0]["src"] == "award:x"
        assert adjacent(db, "hts:1", 1)[0]["src"] == "material:Tin"
        with pytest.raises(ValueError):
            adjacent(db, "material:' OR 1=1", 1)
        for limit in [0, 101]:
            with pytest.raises(ValueError):
                queue(db, "shared", limit)
            with pytest.raises(ValueError):
                profile(db, "0102-311111", limit)


def test_qualified_review_is_a_union_and_smallness_alone_is_insufficient():
    from follow import reasons, referrals

    with duckdb.connect() as db:
        db.execute("""
           CREATE TEMP TABLE pair_review AS SELECT * FROM (VALUES
             ('1000','311111',true,true,9,10,true),
             ('2000','311111',true,false,0,20,false),
             ('3000','311111',true,false,0,20,true),
             ('4000','311111',true,false,0,20,true)
           ) AS p(psc,industry,few_recipients,few_offers,known,awards,small_majority);
           CREATE TEMP TABLE vehicle_review AS SELECT * FROM (VALUES
             ('1000','311111',0,0),('2000','311111',20,0),
             ('3000','311111',19,0),('4000','311111',20,1)
           ) AS v(psc,industry,explained,multi_base);
           CREATE TEMP TABLE recurrence AS SELECT * FROM (VALUES
             ('1000','311111',true),('1000','311111',true),('3000','311111',false)
           ) AS r(psc,industry,different);
        """)
        sql(db, "referrals")
        counts = referrals(db)
        assert counts["distinct_pairs"] == 2
        assert counts["overlap"] == 1 and counts["small_majority"] == 1
        assert len(reasons({"check_bidders": True, "check_base": False, "check_sub": True})) == 2
