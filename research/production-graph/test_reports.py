import hashlib
from datetime import date
from zipfile import ZipFile

import duckdb
import owner_periods
import parent_check
import product_graph
import pytest
import reports
from paper_trace import flags
from treasury_inputs import EXPORT, file_digest, ingest, order, request_hash, verified_years


def tables(db):
    db.execute("""
    CREATE TEMP TABLE filings(
        seller VARCHAR, buyer VARCHAR, award VARCHAR, buyer_parent VARCHAR, country VARCHAR,
        label VARCHAR, fy INTEGER, reported DATE, report VARCHAR, subnumber VARCHAR,
        fund VARCHAR, fund_name VARCHAR, amount INTEGER, scope VARCHAR,
        performance VARCHAR, duns VARCHAR, state VARCHAR, street VARCHAR, zip VARCHAR,
        seller_parent VARCHAR, it_terms BOOLEAN
    );
    CREATE TEMP TABLE actions(
        award VARCHAR,buyer VARCHAR,transaction_key VARCHAR, country VARCHAR, origin VARCHAR,
        psc VARCHAR, modification VARCHAR,amount INTEGER
    );
    INSERT INTO actions VALUES
        ('a','000000000001','t','USA','CN','5961','0',14),
        ('a','000000000001','u','USA','CN','5961','1',-2),
        ('a','000000000001','v','USA',NULL,'5961','2',0);
    ALTER TABLE actions ADD COLUMN label VARCHAR;
    ALTER TABLE actions ADD COLUMN parent_name VARCHAR;
    ALTER TABLE actions ADD COLUMN parent_key VARCHAR;
    ALTER TABLE actions ADD COLUMN parent_raw VARCHAR;
    ALTER TABLE actions ADD COLUMN ownership VARCHAR;
    ALTER TABLE actions ADD COLUMN fund VARCHAR;
    INSERT INTO filings(seller,buyer,award,country,label,fy,reported,report,amount) VALUES
        ('000000000002','000000000001','a','CN','Same Inc.',2025,'2025-01-05','x',12),
        ('000000000002','000000000003','a','CHN','SAME INC',2025,'2025-01-06','y',4),
        ('000000000002','000000000001','a','CN','Same Inc.',2024,'2024-01-05','z',3),
        ('000000000004','000000000001','b','CN','SAME INC',2025,'2025-01-05','q',8),
        ('000000000004','000000000001','c','HK','SAME INC',2025,'2025-01-05','w',6),
        ('bad','000000000001','b','CN','Other Inc',2025,'2025-01-07','e',1)
    """)
    db.execute((reports.HERE / "report-views.sql").read_text())


def test_no_join_fanout_and_distinct_countries():
    with duckdb.connect() as db:
        tables(db)
        result = reports.summary(db)
        x = result["matched"]
        assert (x["reports"], x["award_only"], x["pair"], x["cn"]) == (5, 2, 1, 4)
        assert result["diagnostic"]["missing_id"] == 1
        cn, hk = result["reach"]
        assert (cn["sellers"], cn["both"], hk["sellers"]) == (2, 1, 1)
        assert reports.case(db, "same Inc", "CN")["sellers"] == 2
        all_actions = next(x for x in result["prime"] if x["category"] == "all")
        assert (all_actions["cn_recipients"], all_actions["cn_origin_awards"]) == (0, 1)
        assert (all_actions["negative"], all_actions["mod_other"]) == (1, 1)
        assert all_actions["null_origin"] == 1


def test_homonym_and_wrong_identifier_cannot_corroborate():
    with duckdb.connect() as db:
        tables(db)
        db.execute("""UPDATE filings SET label='KUKA Robotics Corporation', country='USA',
                   street='Test St.',zip='01234-5678',state='MI'""")
        r = {
            "recipient_name": parent_check.KUKA,
            "recipient_uei": "000000000002",
            "parent_recipient_name": parent_check.MIDEA,
            "location": {"address_line1": "TEST ST", "zip5": "01234", "state_code": "MI"},
        }
        parent_check.corroborate(db, {"recipient": r})
        assert db.execute("""SELECT countif(exact_uei AND address_match),countif(address_match)
                           FROM checked""").fetchall() == [(3, 6)]
        db.execute("""ATTACH ':memory:' AS gleif;
        CREATE TABLE gleif.lei2 AS SELECT 'l' lei,'KUKA ROBOTICS CORPORATION' legal_name,
          'US-MI' jurisdiction,'US' legal_country,'ACTIVE' entity_status;
        CREATE TABLE gleif.rr AS SELECT 'l' start_id,'p' end_id,'LEI' start_type,'LEI' end_type,
          'IS_ULTIMATELY_CONSOLIDATED_BY' relationship_type,'ACTIVE' relationship_status,
          'PUBLISHED' registration_status""")
        db.execute((reports.HERE / "parents.sql").read_text())
        assert db.execute("FROM candidates").fetchall() == []
        with pytest.raises(ValueError, match="relationship"):
            parent_check.corroborate(db, {"recipient": dict(r, parent_recipient_name="Other")})


def test_accounting_date_is_not_effective_date():
    with duckdb.connect() as db:
        src = [
            """ 'a' AS "Relationship.StartNode.NodeID",'b' AS "Relationship.EndNode.NodeID",
        'direct' AS "Relationship.RelationshipType",'ACTIVE' AS "Relationship.RelationshipStatus",
        'PUBLISHED' AS "Registration.RegistrationStatus" """
        ]
        for i in range(1, 6):
            kind = "RELATIONSHIP_PERIOD" if i == 4 else "ACCOUNTING_PERIOD"
            src.append(f"""'{kind}' AS "Relationship.Period.{i}.periodType",
                        '202{i}-01-02' AS "Relationship.Period.{i}.startDate",
                        NULL::VARCHAR AS "Relationship.Period.{i}.endDate" """)
        row = db.execute(f"SELECT {parent_check.period_columns()} FROM (SELECT {','.join(src)})")
        assert str(row.fetchall()[0][-2]) == "2024-01-02"


def test_year_loading_and_changed_bytes(tmp_path):
    folder = tmp_path / "industry"
    folder.mkdir()
    path = folder / "fy2024-2024.zip"
    with ZipFile(path, "w") as z:
        for i in (1, 2):
            z.writestr(f"{i}.csv", f"x,y\n{i},2024\n")
    record = {
        "rows": 2,
        "bytes": path.stat().st_size,
        "sha256": file_digest(path),
        "request_sha256": request_hash(2024),
    }
    inputs = {"endpoint": EXPORT, "years": {"2024": record}}
    assert list(verified_years(tmp_path, inputs)) == [(2024, path, 2)]
    assert order(2024)["filters"]["date_range"]["start_date"] == "2023-10-01"
    with duckdb.connect() as db:
        ingest(db, path, "f", "x", 2, "y='2024'")
        assert db.execute("SELECT count(*) FROM f").fetchall() == [(2,)]
        with pytest.raises(ValueError, match="eligible"):
            ingest(db, path, "g", "x", 2, "y='2023'")
    path.write_bytes(b"a" * record["bytes"])
    with pytest.raises(ValueError, match="FY2024"):
        list(verified_years(tmp_path, inputs))


def test_paper_tokens_are_separate_claims():
    assert not flags("", "", "NANOLN2")["body"]
    r = flags(None, None, "Obtained from NanoLN. No responsibility accepted by DARPA.")
    assert r["attribution_and_token"] and not r["purchase"]
    q = flags("NanoLN device", None, "wafer purchased from Jinan Jingzheng")
    assert q["purchase"] and not q["body_only"] and not q["purchase_and_token"]
    assert flags(None, "NANOLN", None)["title_or_abstract"]


def test_column_swap_is_not_an_ownership_change():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE incoming AS
        SELECT 'k' AS contract_award_unique_key, 'i' AS contract_transaction_unique_key,
            'buyer' AS recipient_uei, 'USA' AS recipient_country_code,
            'USA' AS country_of_product_or_service_origin_code,
            's' AS product_or_service_code,'0' AS modification_number,
            '1' AS federal_action_obligation,'097' AS funding_agency_code,
            'Name' AS recipient_name, 'Parent' AS recipient_parent_name,
            'parent' AS recipient_parent_uei, 'Raw' AS recipient_parent_name_raw,
            x AS domestic_or_foreign_entity,y AS domestic_or_foreign_entity_code
        FROM (VALUES ('A','U.S. OWNED BUSINESS'), ('U.S. OWNED BUSINESS','A'),
              ('C','FOREIGN-OWNED BUSINESS INCORPORATED IN THE U.S.'),(NULL,NULL)) t(x,y)
        """)
        sql = "SELECT " + (reports.HERE / "prime-fields.sql").read_text() + " FROM incoming"
        db.execute("CREATE VIEW translated AS " + sql)
        assert db.execute(
            "SELECT ownership_code FROM translated ORDER BY 1 NULLS LAST"
        ).fetchall() == [("A",), ("A",), ("C",), (None,)]
        db.execute(
            "UPDATE incoming SET domestic_or_foreign_entity_code='unknown' "
            "WHERE domestic_or_foreign_entity IS NULL"
        )
        with pytest.raises(duckdb.InvalidInputException, match="Unrecognized"):
            db.execute("SELECT * FROM translated").fetchall()


def test_pinned_totals_and_controls():
    import json

    x = json.loads((reports.HERE / "purchasing-results.json").read_bytes())
    manifest = json.loads(reports.MANIFEST.read_bytes())
    assert list(manifest["years"]) == [str(y) for y in range(2011, 2027)]
    assert sum(y["reports"] for y in x["years"]) == sum(
        y["rows"] for y in manifest["years"].values()
    )
    assert all(y["cn_positive"] + y["cn_negative"] + y["cn_zero"] == y["cn"] for y in x["years"])
    for p in x["prime"]:
        assert p["actions"] == p["transaction_keys"]
        assert p["cn_origin"] == p["positive"] + p["negative"] + p["zero"]
        assert p["cn_origin"] == p["mod_zero"] + p["mod_other"] + p["mod_missing"]
    a = x["august"]["all_pairs"]
    assert a["pairs"] == a["unique_transactions"]
    assert a["changed_parent_id"] < a["changed_parent"]
    assert a["changed_ownership_code"] < a["changed_ownership"]
    assert x["parent_review"]["in_period"]["primes"] == 2
    assert x["cases"]["lithium"]["sellers"] == 2


def period_fixture(db):
    tables(db)
    db.execute("CREATE TEMP TABLE candidates(dummy INTEGER)")  # separate GLEIF check
    digest = hashlib.sha256(b"EXAMPLE INC|1 TEST DR STE 3|XX|00000").hexdigest()
    sample = {
        "company": "Example, Inc.",
        "opening": "2018-01-01",
        "closing": "2020-01-01",
        "profile_sha256": digest,
        "report_label": "First",
        "successor_label": "Later",
    }
    db.execute("""
        INSERT INTO filings(seller, buyer,country,label,duns,street,state,zip,
                             seller_parent,fy,reported,award,subnumber,report,amount,it_terms)
        SELECT s,b,'US','EXAMPLE INC','000000003',street,'XX','00000-1234',
          'Later Co',year(day::DATE),day::DATE,'a','b',rep,v,true FROM (VALUES
          ('000000000007','000000000001','1 Test Drive, Suite 3','2018-01-01','start',9),
          ('000000000007','000000000001','1 Test DR STE 3','2018-07-03','a',7),
          ('000000000007','000000000001','new office','2019-07-01','b',13),
          ('000000000007','000000000001','new office','2020-01-01','end',8)
        ) AS fake(s,b,street,day,rep,v);
        INSERT INTO filings(seller,buyer,country,label,duns,street,state,zip,
                             fy,reported,amount)
        VALUES ('000000000008','000000000002','US','Example Inc.','000000004',
                '1 Test Dr STE 4','XX','00000',2018,'2018-07-01',99)
    """)
    return [sample]


def test_intervals_do_not_backdate_the_successor():
    with duckdb.connect() as db:
        data = owner_periods.check(db, period_fixture(db))
    (screen,) = data["screen"]
    assert screen["candidate_ids"] == 2 and screen["anchored_ids"] == 1
    assert screen["on_close"] == 2
    (row,) = [x for x in data["periods"] if x["era"] == "between"]
    assert row["reports"] == row["successor_label"] == 2
    assert row["same_profile"] == row["buyers"] == 1
    assert row["cents"] == 2000
    assert data["numbers"][0]["one_high_cents"] == 1300
    assert data["persistence"][0]["repeat_buyers"] == 1
    assert data["peers"][0]["others"] == 1
    assert data["peers"][0]["similar_reports"] == 0


@pytest.mark.parametrize("change", ["street='1 Test DR STE 3'", "duns='000000003'"])
def test_ambiguous_identifier_pair_or_address_forces_abstention(change):
    with duckdb.connect() as db:
        periods = period_fixture(db)
        db.execute(f"UPDATE filings SET {change} WHERE seller='000000000008'")
        data = owner_periods.check(db, periods)
        assert not data["periods"] and not data["persistence"]
        assert data["screen"][0]["retained"] == 0


def test_as_of_view_excludes_undated_and_boundary_links():
    for day in ["2016-12-05", "2021-07-02", "2026-01-01"]:
        edges, _ = product_graph.records(date.fromisoformat(day))
        assert all("Ingram" not in edge.start for edge in edges)
    rows, _ = product_graph.records(date(2019, 1, 1))
    assert {r.kind for r in rows} == {"indirect_control", "investor_consortium"}
    assert all(r.before and r.after for r in rows)
