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


def test_membership_at_thresholds():
    from exporter_groups import scopes

    assert scopes(False, 10**10) == {"all": True, "ranked": False, "10B": True, "100B": False}
    assert scopes(True, 10**11)["100B"]
    assert not scopes(True, 10**10 - 1)["10B"]
    with pytest.raises(ValueError):
        scopes(True, None)


def test_packet_masks_results_and_keeps_all_discordant_unknowns():
    from gap_review import select

    rows = [
        (2004, 1, "0001", 1, 0, None, 2, "AAA"),
        (2004, 2, "0001", 0, 1, None, 0, "BBB"),
        (2004, 3, "0001", 0, 1, True, 3, "CCC"),
        (2004, 4, "0001", 1, 0, False, 3, "DDD"),
        (2004, 5, "0001", 1, 1, None, 0, "EEE"),
        (2004, 6, "0001", 1, 0, False, 1, "FFF"),
    ]
    records, summary = select(rows, 1)
    assert (records, summary) == select(reversed(rows), 1)
    assert set(summary.values()) == {1}
    assert {r["atlas_country"] for r in records} == {1, 2, 3, 4}
    assert all(set(r) == {"iso3", "atlas_country", "id", "years", "hs92"} for r in records)
    with pytest.raises(ValueError, match="controls"):
        select(rows, 2)
