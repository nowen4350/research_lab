from itertools import product

import duckdb
import pytest
from budget import choose, grade
from chain_views import name_terms, sql
from flows import form_codes
from forms_review import classify, rules
from offer_models import score
from waivers import identifier


def test_specific_forms():
    assert len(form_codes()) == 103
    assert len(rules()) >= 20
    assert classify("Delivery order 2 for TITANIUM INGOTS") == "titanium ingot"
    assert classify("TITANIUM INGOTS AND TANTALUM INGOTS") == "review separately"
    assert classify("Manganese metal") == "review separately"
    assert classify("Electrolytic Manganese Metal sampling services") == "service or other scope"
    assert classify("GERMANIUM (GE) WAFER STORAGE AND ROTATION") == "service or other scope"
    assert classify("Natural Graphite") == "review separately"
    assert classify("nickel niobium") != "niobium metal"
    assert classify("FERRONIOBIUM") == "ferroniobium"
    assert classify("SCANDIUM OXIDE") != "scandium metal"
    assert classify(None) == "review separately"


def test_waiver_ids():
    assert identifier(" abcd-11-b-2233 ") == "ABCD11B2233"
    assert identifier("ABCD11B2233/ABCD11B2234") is None
    assert identifier("DOD") is None


def test_fixed_queue_keeps_zeroes():
    rows = [
        dict(industry="323333", psc=f"{i:04}", awards=100 - i, recipients=2, known=n, one_bid=s)
        for i, (n, s) in enumerate([(5, 5), (22, 20), (21, 20), (40, 20)])
    ]
    q = choose(rows, 2)
    assert q["repeat"] == [("0002", "323333"), ("0001", "323333")]
    assert q["fraction"][0] == q["few"][0]
    observed = {q["repeat"][0]: {"n": 4, "singles": 3, "missing": 2}}
    g = grade(q["repeat"], observed)
    assert g["budget"] == 2 and g["hits"] == 0 and g["absent"] == g["sparse"] == 1
    assert g["all_multi"] == 0 and g["all_one"] == 1


def test_full_budget_no_implicit_coverage():
    with pytest.raises(ValueError):
        score([], [])


def test_subcontract_identity_and_shared_word():
    with duckdb.connect() as db:
        db.execute("""
           CREATE TEMP TABLE current_actions(award VARCHAR, uei VARCHAR,owner VARCHAR,
            psc VARCHAR DEFAULT '9520', industry VARCHAR DEFAULT '331110',
            signed_day DATE DEFAULT '2025-04-01',obligation INT DEFAULT 5,
            offers VARCHAR DEFAULT '2',
            action_id VARCHAR,modification VARCHAR DEFAULT '0',office VARCHAR,solicitation VARCHAR,
            form VARCHAR DEFAULT 'B',origin VARCHAR,size_class VARCHAR,
            vehicle VARCHAR,vehicle_agency VARCHAR);
           INSERT INTO current_actions(award,uei,owner) VALUES
            ('x','111111111111','AAAAAAAAAAAA'),('y','222222222222','BBBBBBBBBBBB'),
            ('z','333333333333','CCCCCCCCCCCC'),('u','444444444444','CCCCCCCCCCCC');
           CREATE TEMP VIEW observed_primes AS FROM current_actions;
           CREATE TEMP TABLE sub_actions(award VARCHAR,sub_no VARCHAR,prime_uei VARCHAR,uei VARCHAR,
             detail VARCHAR,owner VARCHAR,obligation INT DEFAULT 1,
             signed_day DATE DEFAULT '2025-05-01');
           INSERT INTO sub_actions(award,sub_no,prime_uei,uei,detail) VALUES
             ('x','1','111111111111','123456789012','Aluminum'),
             ('x','1','111111111111','123456789012','Aluminum'),
             ('y','2','222222222222','123456789012','Aluminum'),
             ('z','3','333333333333','777777777777','Aluminum'),
             ('u','3','444444444444','777777777777','Aluminum'),
             ('x','4','222222222222','000000000001','Copper'),
             ('y','5','222222222222','222222222222','Copper'),
             ('no','6','222222222222','000000000001','Copper'),
             ('x','7','111111111111','123456789012','Copper'),
             ('x','7','111111111111','123456789013','Copper');
           INSERT INTO sub_actions(award,sub_no,prime_uei,uei,detail,signed_day) VALUES
             ('x','8','111111111111','000000000007','Copper','2025-01-01');
           CREATE TEMP TABLE minerals_map AS
             SELECT * FROM (VALUES ('Copper'),('Aluminum')) AS t(material);
        """)
        name_terms(db)
        for s in ("build", "subcontract", "safeguards"):
            sql(db, s)
        assert db.execute("SELECT sum(positive_rows),count(*) FROM sub_paths").fetchall() == [
            (11, 9)
        ]
        assert db.execute("SELECT count(*) FROM shared").fetchall() == [(2,)]
        assert db.execute("SELECT material,parents FROM same_word").fetchall() == [("Aluminum", 2)]
        statuses = dict(
            db.execute("SELECT status,count(*) FROM sub_paths GROUP BY status").fetchall()
        )
        assert statuses == {
            "eligible": 4,
            "same entity": 1,
            "missing or disputed entity": 1,
            "prime discrepancy": 1,
            "prime observed later": 1,
            "no positive prime action": 1,
        }


def test_reserve_bounds_exhaust_every_small_allocation():
    for a, b, k in product(range(6), repeat=3):
        # Enumerate dedicated allocations for both order calendars.
        states = [
            (i, j, z)
            for i, j, z in product(range(a + 1), range(b + 1), range(k + 1))
            if i + z >= a and j + z >= b
        ]
        either = min(i + j + z for i, j, z in states)
        both = min(
            i + j + z
            for i, j, z in states
            if any(i + t >= a and j + z - t >= b for t in range(z + 1))
        )
        assert either == a + b - min(a, b, k)
        assert both == a + b
