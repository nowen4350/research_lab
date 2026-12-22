import duckdb
import pytest
from network import HERE, report


@pytest.fixture
def graph():
    with duckdb.connect() as db:
        db.execute("""
        ATTACH ':memory:' AS procurement;
        ATTACH ':memory:' AS registry;
        ATTACH ':memory:' AS sec;
        CREATE TABLE procurement.contracts(recipient_uei VARCHAR,recipient_parent_uei VARCHAR,
          cage_code VARCHAR,recipient_name VARCHAR);
        INSERT INTO procurement.contracts VALUES (' aaaaaaaaaaaa ','AAAAAAAAAAAA','01234','Acme');
        CREATE TABLE registry.rr(start_id VARCHAR,end_id VARCHAR,relationship_type VARCHAR,
          relationship_status VARCHAR,registration_status VARCHAR,
          start_type VARCHAR,end_type VARCHAR);
        CREATE TABLE registry.lei2 AS SELECT * FROM (VALUES
          ('11111111111111111111','A-B Test'),('22222222222222222222','A B Test')
        ) t(lei,legal_name);
        CREATE TABLE sec.filers AS SELECT '001' cik,'11111111111111111111' lei,'A-B Test' AS name;
        CREATE TABLE raw AS SELECT * FROM (VALUES
         ('AAAAAAAAAAAA','BBBBBBBBBBBB','1','CN','BBBBBBBBBBBB','A-B Test','Acme'),
         ('AAAAAAAAAAAA','BBBBBBBBBBBB','1',NULL,'BBBBBBBBBBBB','A-B Test','Acme'),
         ('AAAAAAAAAAAA','AAAAAAAAAAAA','2','US',NULL,'Acme','Acme'),
         ('BBBBBBBBBBBB','CCCCCCCCCCCC','3','CHN',NULL,'A B Test','A-B Test'),
         ('bad','CCCCCCCCCCCC','4','CN',NULL,'A B Test','Acme')
        ) t(prime_awardee_uei,subawardee_uei,prime_award_unique_key,subawardee_country_code,
            subawardee_parent_uei,subawardee_name,prime_awardee_name);
        """)
        db.execute((HERE / "network.sql").read_text())
        db.execute("""ALTER TABLE raw ADD COLUMN prime_awardee_zip_code VARCHAR;
        ALTER TABLE raw ADD COLUMN subawardee_zip_code VARCHAR;
        ALTER TABLE raw ADD COLUMN prime_awardee_address_line_1 VARCHAR;
        ALTER TABLE raw ADD COLUMN subawardee_address_line_1 VARCHAR;
        ALTER TABLE raw ADD COLUMN prime_awardee_country_code VARCHAR;""")
        db.execute((HERE / "address.sql").read_text())
        yield db


def test_ids_and_names(graph):
    assert graph.sql("SELECT name_key('Élan, 有限公司'),uei('Bad')").fetchall() == [
        ("ÉLAN 有限公司", None)
    ]
    result = report(graph)
    assert result["reports"][0]["excluded"] == 1
    assert result["names"][0]["shared"] == 1
    exact, normalized = result["matching"][:2]
    assert exact["agrees"] == 1 and normalized["ambiguous"] == 1
    assert graph.sql(
        "SELECT count(*) FROM edges WHERE src=dst OR kind LIKE '%parent'"
    ).fetchall() == [(1,)]
    assert graph.sql(
        "SELECT count(*) FROM edges WHERE src LIKE 'uei:%' AND dst LIKE 'lei:%'"
    ).fetchall() == [(0,)]


def test_removal(graph):
    any_cn, all_cn = report(graph)["removal"]
    assert any_cn["removed_ids"] == 2 and all_cn["removed_ids"] == 1
    assert any_cn["before_edges"] == 3 and any_cn["lost_edges"] == 2
    assert any_cn["removed_primes"] == 1 and any_cn["isolated_primes"] == 1
    assert all_cn["remaining"] == 2 and all_cn["isolated_primes"] == 1
    assert graph.sql("SELECT lost_edges FROM impact([]::VARCHAR[])").fetchall() == [(0,)]
    assert graph.sql(
        "SELECT lost_edges FROM impact(['BBBBBBBBBBBB','BBBBBBBBBBBB'])"
    ).fetchall() == [(2,)]


def test_address_score(graph):
    graph.execute("""
    DELETE FROM raw;
    INSERT INTO raw (prime_awardee_uei,prime_awardee_name,prime_awardee_zip_code,
      prime_awardee_address_line_1,prime_awardee_country_code,subawardee_uei,
      subawardee_name,subawardee_zip_code,subawardee_address_line_1,subawardee_country_code)
    VALUES ('111111111111','Sample Co','01234-5678','1 Road Ste 1','USA','222222222222',
      'Sample Co','01234','1 Road Ste 2','US'),
    ('222222222222','Sample Co','01234','1 Road Ste 2','USA','333333333333',
      'Sample Co','01234','1 Road Ste 3','US');
    DROP VIEW accuracy;
    DROP TABLE ranks;
    DROP TABLE queries;
    DROP TABLE directory;
    DROP TABLE profiles;
    DROP MACRO zip5;
    """)
    graph.execute((HERE / "address.sql").read_text())
    assert graph.sql("""
        SELECT stratum, correct,wrong,abstain FROM accuracy
        WHERE method='strict' ORDER BY stratum
    """).fetchall() == [("absent", 0, 0, 1), ("same_address", 1, 0, 0)]
