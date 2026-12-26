import duckdb
import pytest
from chain_views import sql
from offer_models import chosen, fit, outcome, predict, score


def test_hypothetical_ridge():
    assert fit([[1, 0], [1, 1]], [0, 1]) == pytest.approx([1 / 3, 1 / 3])
    assert fit([[1, 0], [1, 0]], [0, 1]) == pytest.approx([0.5, 0])
    with pytest.raises(ValueError):
        fit([], [])


def test_review_and_denominator():
    pred = [
        dict(industry="311111", psc=str(i), purchasing=0.5, count=0.5, history=0.5, materials=0.5)
        for i in reversed(range(10))
    ]
    observed = [
        dict(industry="311111", psc=str(i), n=5 if i else 4, missing=2, singles=1)
        for i in range(10)
    ]
    assert outcome(observed[1], True) == 3 / 7
    assert outcome(observed[1], False) == 1 / 7
    assert [r["psc"] for r in chosen(pred, "count")] == ["0", "1"]
    result = score(pred, observed)
    assert result["scorable"] == 9
    assert result["models"]["materials"]["early_bounds"] == [0.1, 0.6]
    assert result["models"]["materials"]["brier"] == 0.25
    assert result["materials_vs_purchasing"]["decision"] == "open"
    with pytest.raises(ValueError):
        predict([], [], [])


def test_collapsing_buyers_and_old_solicitations():
    with duckdb.connect() as db:
        db.execute("""
          CREATE TEMP TABLE current_actions(
            award VARCHAR, solicitation VARCHAR, psc VARCHAR DEFAULT '0001',
            uei VARCHAR DEFAULT 'AAAAAAAAAAAA',offers VARCHAR DEFAULT '1',
            vehicle VARCHAR DEFAULT NULL,owner VARCHAR DEFAULT 'BBBBBBBBBBBB',
            form VARCHAR DEFAULT 'B',industry VARCHAR DEFAULT '311111',
            signed_day DATE DEFAULT '2026-06-01',office VARCHAR DEFAULT 'x',
            vehicle_agency VARCHAR DEFAULT 'test',origin VARCHAR DEFAULT 'USA',
            size_class VARCHAR DEFAULT 'S',obligation INT DEFAULT 1,
            modification VARCHAR DEFAULT '0');
          INSERT INTO current_actions(award,solicitation) VALUES
            ('1','S'),('2','S'),('3','Z'),('4','K'),('5','Q'),('6','J'),('7','H');
          INSERT INTO current_actions(award,solicitation,psc) VALUES ('8','Q','X999');
          INSERT INTO current_actions(award,solicitation,offers) VALUES
            ('9','J','2'),('10','zero','0');
          INSERT INTO current_actions(award,solicitation,uei) VALUES
            ('7','H','YYYYYYYYYYYY'),('11','G','bad');
          INSERT INTO current_actions(award,solicitation,vehicle,form) VALUES
            ('12','U','v','C'),('13','V','v','C');
          CREATE TEMP TABLE previous_actions AS SELECT * FROM current_actions WHERE false;
          INSERT INTO previous_actions(office,solicitation,award) VALUES ('x','Z','0'),('y','Y','4')
        """)
        sql(db, "build")
        sql(db, "later")
        assert db.execute("SELECT n,singles,missing FROM outcomes").fetchall() == [(1, 1, 2)]
        assert db.execute("SELECT awards,arrangements,families FROM history").fetchall() == [
            (10, 9, 1)
        ]
