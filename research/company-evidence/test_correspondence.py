from pathlib import Path

import duckdb


def test_shared_threshold_and_case_deduplication():
    with duckdb.connect() as db:
        db.execute("""
            ATTACH ':memory:' AS base;
            CREATE TABLE base.owner AS SELECT i::VARCHAR serial_no, 'A'||i own_name,
                '10' own_type_cd, 'CN' own_nalty_country_cd, 'CN' own_addr_country_cd,
                IF(i=1,'99','03') own_entity_cd FROM range(1,13) r(i);
            INSERT INTO base.owner SELECT * FROM base.owner WHERE serial_no='1';
            CREATE TABLE raw_case_file AS SELECT DISTINCT serial_no,
                IF(serial_no='11',' ','lawyer') attorney_name, DATE '2020-01-01' filing_dt
                FROM base.owner;
            CREATE TABLE raw_correspondent AS SELECT serial_no,
                IF(serial_no='12','Box','1 Main') cor_addr_2,'City 12345-0000' cor_addr_3,
                'United States' cor_addr_4, NULL::VARCHAR cor_addr_5 FROM raw_case_file;
            CREATE TABLE base.statement AS SELECT * FROM (VALUES
                ('1','GS009','integrated circuits'),('1','GS009','semiconductor'),
                ('2','ZZ','microprocessor')) t(serial_no,statement_type_cd,statement_text)
        """)
        result = db.execute(Path(__file__).with_name("correspondence.sql").read_text())
        broad, strict = result.fetchall()
        assert broad[:10] == ("broad", 12, 11, 10, 1, 1, 10, 1, 1, 1)
        assert strict[:6] == ("strict", 11, 10, 9, 1, 0)
