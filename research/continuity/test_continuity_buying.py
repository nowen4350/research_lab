"""Independent checks for the counting units and changing selection of contracts."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import accounting
import duckdb
import firms
import pytest


@pytest.fixture(scope="module")
def contracts():
    # Production loads use the same sibling path set by just verify-continuity-data.
    with pytest.MonkeyPatch.context() as paths:
        paths.syspath_prepend(str(Path(__file__).resolve().parents[1] / "production-graph"))
        import contracts

    return contracts


@pytest.fixture
def db():
    with duckdb.connect(":memory:") as con:
        con.execute("""
            CREATE TABLE annual (
                action_id INT, award VARCHAR, offers VARCHAR, vehicle_id VARCHAR,
                recipient VARCHAR DEFAULT 'AA0000000001', amount INT DEFAULT 1,
                action_day DATE DEFAULT '2025-03-31', industry VARCHAR DEFAULT '317000',
                psc VARCHAR DEFAULT '1234', parent_id VARCHAR DEFAULT '',
                size_class VARCHAR DEFAULT 'S', origin VARCHAR DEFAULT 'CA',
                office_country VARCHAR DEFAULT 'US', competed VARCHAR DEFAULT 'A',
                form VARCHAR DEFAULT 'DO', vehicle_agency VARCHAR DEFAULT 'TEST',
                vehicle_kind VARCHAR DEFAULT 'S', vehicle_label VARCHAR DEFAULT 'SINGLE AWARD'
            );
            INSERT INTO annual(action_id,award,offers,vehicle_id) VALUES
                (1,'a','+1','p'),(2,'a','1.00','p'),
                (3,'b','2','p'),(4,'b','1','p'),
                (5,'c','0','q'),(6,'d','three','q'),
                (7,'e','1','p'),(8,'e','2','p'),
                (9,'f','2',''),(10,'g','2','z'),
                (11,'h','1.5','r'),(12,'i',NULL,'r'),
                (13,'j','1','r'),(14,'k','1','r'),
                (15,'l','1','r'),(16,'m','1','s');
            UPDATE annual SET recipient = 'AA0000000002' WHERE action_id=8;
            UPDATE annual SET action_day = '2024-10-01' WHERE action_id=1;
            UPDATE annual SET vehicle_kind = 'M' WHERE award IN ('c','g');
            UPDATE annual SET vehicle_label = 'MULTIPLE AWARD' WHERE award='g';
            UPDATE annual SET action_day='2025-04-01' WHERE award='j';
            UPDATE annual SET amount=-1 WHERE award='k';
            UPDATE annual SET psc='S012' WHERE award='l';
            UPDATE annual SET industry='317' WHERE award='m'
        """)
        yield con


def test_units(db, contracts):
    pair = contracts.cohort(db, 2025, True)
    product_scope = contracts.cohort(db, 2025)
    assert pair == dict(actions=12, awards=9, ambiguous=1, keys=9, offers=3)
    assert product_scope == dict(actions=13, awards=10, ambiguous=1, keys=10, offers=4)
    rows = db.execute("""
        SELECT id,n,sole,many,none_linked FROM finer2025 ORDER BY id
    """).fetchall()
    assert rows == [
        ("a", 1, True, False, False),
        ("b", None, True, False, False),
        ("c", None, False, False, False),
        ("d", None, True, False, False),
        ("f", 2, False, False, True),
        ("g", 2, False, True, False),
        ("h", None, True, False, False),
        ("i", None, True, False, False),
    ]
    assert db.execute("SELECT count(*) FROM prior_vehicles").fetchone() == (4,)


def test_nonunique_action(db, contracts):
    db.execute("UPDATE annual SET action_id=1 WHERE action_id=2")
    with pytest.raises(ValueError, match="action coverage"):
        contracts.cohort(db, 2025, True)


def test_switch_counts(contracts):
    # Each possible completion is one bit per linked arrangement. Enumerate
    # heterogeneous loads and ties, including cases in which status is fixed.
    checked = 0
    for weights in product((1, 2, 4), repeat=4):
        totals = defaultdict(list)
        for bits in product((0, 1), repeat=4):
            totals[sum(bits)].append(sum(w * b for w, b in zip(weights, bits, strict=True)))
        for one in range(1, 6):
            links = dict(
                arrangements=6,
                found=2,
                single_offer_parents=1,
                one=one,
                observed=6,
                orders=6 + sum(weights),
            )
            report = contracts.weights_summary(links, weights)
            crossing = 6 + sum(weights)
            can = [n for n, v in totals.items() if 2 * (one + max(v)) > crossing]
            must = [n for n, v in totals.items() if 2 * (one + min(v)) > crossing]
            assert report["ambiguous"] == bool(can and 0 not in must)
            if report["ambiguous"]:
                assert report["possible_by_weight"] == min(can)
                assert report["necessary_by_weight"] == min(must)
                assert report["at_parent_majority"] == [min(totals[3]), max(totals[3])]
                checked += 1
    assert checked > 350
    with pytest.raises(ValueError, match="mapping"):
        contracts.weights_summary(links, [0, *weights[1:]])


def test_common_support(contracts):
    def row(n, sellers, later, one):
        return dict(prior=n, sellers=sellers, later=later, observed=5, one=one)

    # The second supported stratum has half the weight of the first.
    rows = (
        [row(10, 3, 10, 5)] * 10
        + [row(19, 4, 5, 1)] * 5
        + [row(20, 1, 5, 0)] * 5
        + [row(49, 8, 10, 3)] * 25
        + [row(500, 1, 5, 5), row(9, 1, 10, 5)]
    )
    c, _, used = contracts.contrast(rows)
    assert c["retained"] == [15, 30] and len(used) == 45
    assert c["decision"] == "pass"
    assert c["difference"] == round(float(F(1, 3)), 9)
    assert c["bounds"] == [round(float(F(-1, 15)), 9), round(float(F(13, 30)), 9)]
    assert contracts.contrast(rows[:2])[0]["decision"] == "open"
    assert [firms.by_prior(v) for v in [10, 20, 51, 249, 250, 501]] == [10, 20, 50, 100, 250, 500]
    assert firms.count_fewer([2, 4], [2, 3]) == 3


def test_unknown_due_date():
    # Exhaust all assignments to the four joint cells, grouped by observable margins.
    limits = defaultdict(set)
    for n in range(9):
        for accepted, due in product(range(n + 1), repeat=2):
            for common in range(min(accepted, due) + 1):
                if accepted + due - common <= n:
                    limits[n, accepted, due].add(due - common)
    assert len(limits) == 285
    for margins, values in limits.items():
        low, high = accounting.possible_late(*margins)
        assert values == set(range(low, high + 1))
    with pytest.raises(ValueError):
        accounting.possible_late(5, 6, 2)
