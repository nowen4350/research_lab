from fractions import Fraction as F
from itertools import product

import duckdb
import inputmap as graph
import pytest


def test_all_small_joint_tables():
    # Construct the four cells from integer counts without using the formula.
    for total in range(1, 21):
        for producer in range(total + 1):
            for group in range(1, total + 1):
                shares = [
                    F(x, group) for x in range(group + 1) if 0 <= producer - x <= total - group
                ]
                interval = graph.overlap(F(producer, total), F(group, total))
                assert interval == (min(shares), max(shares))
                assert interval[0] <= F(producer, total) <= interval[1]


def test_bounds():
    for p, b in [(1, 0), (-1, 1), (2, 1), (1, -1), (0, 2)]:
        with pytest.raises(ValueError):
            graph.overlap(F(p), F(b))
    for vals in [(0, 1, 1, 1), (1, 0, 1, 1), (1, 1, -1, 1), (1, 1, 2, 1), (1, 1, 1, -1)]:
        with pytest.raises(ValueError):
            graph.shifted(*vals)


def test_shift_both_sides_and_tie():
    for u, v, d in product(range(1, 6), range(1, 6), range(5)):
        removed = F(d, 4)
        tie = removed * u / v
        assert graph.shifted(u, v, removed, tie) == u
        assert graph.shifted(u, v, removed, tie + F(1, 10)) > u
        if d:
            assert graph.shifted(u, v, removed, tie / 2) < u


def test_benchmark_at_print_precision():
    saved = graph.read(graph.RESULT)
    raw = saved["benchmark"]
    assert graph.report(raw) == saved
    for cells in raw["cells_positive_zero_negative_blank"].values():
        assert cells[0] == sum(cells[1:]) == 402**2
    assert raw["supply"][graph.PROGRAM] == dict(
        total_m=269868, industries=356, largest="541511", largest_m=116107
    )
    assert raw["paths"][graph.PROGRAM]["inputs"] == 101
    assert raw["paths"][graph.HOST]["inputs"] == 175
    assert list(map(F, raw["requirements"]["221100"])) == [F(25855, 10**7), F(130739, 10**7)]
    rates = saved["half_removed_eighth_added"]
    assert F(rates["221100"]["break_even"]) == F(25855, 130739)
    assert rates["221100"]["change_pct"] > 0 > rates["1111B0"]["change_pct"]
    assert saved["programming_one_percent_group"] == [0.0, 1.0]


def test_edges_keep_missing_producer_and_do_not_promote_blanks():
    with duckdb.connect() as db:
        db.execute("""
        CREATE SCHEMA base;
        CREATE TABLE base.industries AS SELECT * FROM
         (VALUES ('i','buyer'),('j','big'),('k','small')) t(industry,title);
        CREATE TABLE base.flows AS SELECT * FROM
         (VALUES ('i','A','power','purchases',10), ('i','B','fuel','purchases',6),
          ('i','C','blank','purchases',NULL),('i','D','other','purchases',0),
          ('i','E','credit','purchases',-1),('j','A','power','supply',21),
          ('k','A','power','supply',7)) t(industry,input_code,input_title,series,amount);
        """)
        assert graph.edges(db, "i") == [
            ("A", "power", 10, "j", "big", 21, 28),
            ("A", "power", 10, "k", "small", 7, 28),
            ("B", "fuel", 6, None, None, None, None),
        ]
        assert graph.sources(db, "A")[1][0][-1] == F(3, 4)
        with pytest.raises(ValueError):
            graph.sources(db, "B")
        with pytest.raises(ValueError):
            graph.edges(db, "unknown")
