"""An invented punctuation collision must not count as two verified entities."""

from pathlib import Path

import duckdb


def test_collisions():
    with duckdb.connect() as db:
        db.execute("""
          CREATE SCHEMA base;
          CREATE SCHEMA registry;
          CREATE SCHEMA primes;
          CREATE SCHEMA reported;
          CREATE TABLE base.owner AS SELECT * FROM (VALUES
            ('10','03','CN','CN','Example-Code'),
            ('10','03','CN','CN','Example Code'),
            ('10','01','CN','CN','Individual'),
            ('20','03','CN','CN','Later Party'),
            ('10','03','CN','US','Other Jurisdiction')
          ) t(own_type_cd,own_entity_cd,own_addr_country_cd,own_nalty_country_cd,own_name);
          CREATE TABLE registry.lei2 AS SELECT * FROM (VALUES
            ('CN','ACTIVE','1','Example Code','Example-Code','Example-Code'),
            ('CN','INACTIVE','2','Example Code',NULL,NULL)
          ) t(jurisdiction,entity_status,lei,legal_name,other_name,transliteration);
          CREATE TABLE primes.contracts AS SELECT 'EXAMPLECODE' AS recipient_name;
          CREATE TABLE reported.subawards AS SELECT 'Individual' AS subrecipient;
        """)
        assert db.execute(Path(__file__).with_name("links.sql").read_text()).fetchone() == (
            2,
            2,
            0,
            0,
            0,
            0,
        )
        assert db.execute(Path(__file__).with_name("sensitivity.sql").read_text()).fetchone() == (
            1,
            2,
            1,
            1,
            0,
            1,
            0,
            1,
        )
