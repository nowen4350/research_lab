from copy import deepcopy
from itertools import product

import duckdb
import pytest
from follow import company, sectors
from supply_trace import BUDGET, evaluate_case, matches, tally


def test_industries_keep_missing_current_year():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE pair_review AS SELECT * FROM (VALUES
          ('1234','336110',2,1),('2345','336110',1,0)
        ) t(psc,industry,reporting_primes,stable_shared);
        CREATE TABLE referrals AS SELECT * FROM (VALUES
          ('1234','336110',false,true)
        ) t(psc,industry,check_bidders,check_base);
        CREATE TABLE recurrence AS SELECT * FROM (VALUES
          ('3456','334111',NULL,NULL),('1234','336110',true,true),
          ('1234','336110',true,false)
        ) t(psc,industry,observed,different);
        """)
        data = sectors(db)
        assert all(v is not None for r in data.values() for v in r.values())
        assert data["334"]["prior_shared"] == 1 and data["334"]["markets"] == 0
        assert data["336"] == {
            "markets": 2,
            "reporting": 1,
            "shared": 1,
            "prior_shared": 1,
            "prior_observable": 1,
            "repeated": 1,
            "reviews": 1,
            "check_bidders": 0,
            "check_base": 1,
        }


def test_uei_links_never_use_names_or_sellers_as_producers():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE entities AS SELECT * FROM (VALUES
          ('A11111111111','Example','prime'), ('B22222222222','Example','sub')
        ) t(uei,label,role);
        CREATE TABLE contracts AS SELECT * FROM (VALUES
          ('A11111111111','X','1000','311111',NULL)
        ) t(uei,award,psc,industry,owner);
        CREATE TABLE sub_paths AS SELECT * FROM (VALUES
          ('B22222222222','X','1000','311111','1','eligible'),
          ('B22222222222','Y','1000','311111','2','same entity')
        ) t(supplier,award,psc,industry,sub_no,status);
        CREATE TABLE purchase_forms AS SELECT * FROM (VALUES
          ('A11111111111','Metal','X','Y','USA',DATE '2025-04-01')
        ) t(uei,item,award,action_id,origin,signed_day);
        CREATE TABLE crosswalk AS SELECT * FROM (VALUES
          ('Metal','Test','broader','123')
        ) t(item,material,scope,code);
        """)
        a, b = (company(db, k, 1) for k in ("A11111111111", "B22222222222"))
        assert a["counts"]["reports"] == b["counts"]["awards"] == 0
        assert b["counts"]["reports"] == 1 and not b["named_forms"]
        assert a["named_forms"][0]["scope"] == "broader"
        with pytest.raises(ValueError):
            company(db, "Example", 1)
        with pytest.raises(ValueError):
            company(db, "C33333333333", 1)


def test_controls_are_market_matched_and_never_reused():
    def row(psc, supplier, parents, reports, chosen=False):
        return dict(
            psc=psc,
            industry="336110",
            supplier=supplier,
            parents=parents,
            reports=reports,
            chosen=chosen,
        )

    rows = [
        row("1000", "A", 3, 5, True),
        row("1000", "B", 2, 3, True),
        row("1000", "C", 2, 5),
        row("1000", "D", 3, 7),
        row("1000", "E", 2, 3),
        row("2000", "F", 3, 5),
    ]
    assert [(x["supplier"], y["supplier"]) for x, y in matches(rows)] == [("A", "D"), ("B", "E")]
    assert matches(rows) == matches(rows[::-1])
    with pytest.raises(ValueError, match="distinct"):
        matches([*rows[:3], rows[-1]])
    with pytest.raises(ValueError, match="duplicated"):
        matches([*rows, rows[0]])


def assigned(i):
    return {
        "case": str(i),
        "psc": "0001",
        "industry": "345678",
        "supplier": str(i),
        "earlier_records": [],
        "minutes": 0,
        "scope": "unknown",
        "alternative": "unknown",
        "production_evidence": "",
        "delivery_evidence": "",
    }


def test_unresolved_not_counted_as_confirmation():
    sheet = [assigned(i) for i in range(4)]
    arms = {str(i): "comparison" if i % 2 else "recurring" for i in range(4)}
    received = deepcopy(sheet[:2])
    with pytest.raises(ValueError, match="No reviews"):
        tally(sheet, arms, received)
    received[0].update(
        minutes=BUDGET,
        scope="same",
        alternative="unavailable",
        production_evidence="trial",
        delivery_evidence="order",
    )
    received[1].update(minutes=30, scope="other", production_evidence="service")
    result = tally(sheet, arms, received)
    assert result["groups"]["comparison"]["unresolved"] == 1
    assert result["groups"]["recurring"]["confirmed"] == result["extra_confirmed"] == 1
    assert result["difference_bounds_in_cases"] == [0, 2]
    with pytest.raises(ValueError, match="repeated"):
        tally(sheet, arms, received + received)
    received[0]["supplier"] = "unknown"
    with pytest.raises(ValueError, match="Changed"):
        tally(sheet, arms, received)


def test_confirmation_needs_both_types_of_evidence():
    row = assigned(1)
    row.update(scope="same", alternative="unavailable", minutes=60)
    for production, delivery in product(["", "record"], repeat=2):
        row.update(production_evidence=production, delivery_evidence=delivery)
        if production and delivery:
            assert evaluate_case(row) == "confirmed"
        else:
            with pytest.raises(ValueError):
                evaluate_case(row)
    row["minutes"] = BUDGET + 1
    with pytest.raises(ValueError, match="minutes"):
        evaluate_case(row)
