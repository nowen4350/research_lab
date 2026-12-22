from pathlib import Path

import duckdb


def test_value_added_and_missing_purchase():
    with duckdb.connect() as db:
        db.execute("""
            ATTACH ':memory:' AS base;
            CREATE TABLE base.industries AS SELECT * FROM (VALUES
                ('511200','publisher',50,100),('541511','programmer',25,100),
                ('334413','device',90,100)) t(industry,title,intermediate_m,output_m);
            CREATE TABLE base.flows AS SELECT * FROM (VALUES
                ('334413','511200','requirements',0.1),
                ('334413','541511','requirements',0.2),
                ('334413','511200','purchases',1),
                ('334413','541511','purchases',NULL)) t(industry,input_code,series,amount)
        """)
        query = Path(__file__).with_name("cost.sql").read_text()
        assert db.execute(query).fetchall() == [("334413", "device", None, 1000, 1800, 2000)]
        db.execute("UPDATE base.flows SET amount=0 WHERE amount IS NULL")
        assert db.execute(query).fetchone()[2] == 100
