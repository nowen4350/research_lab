from pathlib import Path

import duckdb


def test_preserve_mode_and_one_sided_states():
    with duckdb.connect() as db:
        db.execute("""
            ATTACH ':memory:' AS base;
            CREATE TABLE base.freight AS SELECT * FROM (VALUES
              ('1','35','1','A','A',10,30),
              ('1','35','1','B','B',10,10),
              ('1','35','2','A','C',20,40),
              ('2','35','1','B','A',90,90)
            ) t(trade_type,sctg2,dms_mode,dms_origst,dms_destst,tons_2022,value_2022)
        """)
        # Mode 2 cannot stay local, even under independent pairing.
        assert db.execute(Path(__file__).with_name("freight.sql").read_text()).fetchall() == [
            ("35", "dollars", 50, 31.25),
            ("35", "tons", 50, 25),
        ]
