import duckdb
import pytest
from persistence import followup


def test_three_valued_logic_with_absent_years():
    with duckdb.connect() as db:
        db.execute("""
        CREATE SCHEMA base;
        CREATE TABLE base.hs92_country_product_year_4 AS
        SELECT * FROM (VALUES
           (1,'a',2007,1,1000000),(1,'a',2008,1,1000000),(1,'a',2009,1,1000000),
           (1,'b',2007,1,999999),(1,'b',2009,1,1000000),
           (1,'c',2008,1,1000000),(1,'c',2009,1,1000000),
           (1,'d',2008,0,NULL)
        ) t(country_id,product_hs92_code,year,export_rca,export_value)
        """)
        followup(db, 1_000_000)
        assert db.execute(
            "SELECT sustained,endpoint FROM outcomes ORDER BY product_hs92_code"
        ).fetchall() == [(True, True), (False, True), (None, True), (False, None)]
        db.execute("INSERT INTO base.hs92_country_product_year_4 VALUES (1,'a',2009,1,1000000)")
        with pytest.raises(ValueError, match="duplicate"):
            followup(db, 1_000_000)


def test_reversal_needs_a_strict_win():
    from followup_gaps import reversal

    assert reversal([0.125, 0.5, 1], 1.5) == 3
    assert reversal([0.5, 1], 1.5) is None
