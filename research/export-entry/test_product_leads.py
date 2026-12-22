import json

import pytest
from atlas_data import HERE
from product_leads import UNNAMED, Leads, bind, inclusion, metrics, report
from threshold import Candidate, Sorts, queues


def test_equal_chance_at_boundary_and_small_population():
    assert inclusion([0.5, 1, 0.5, 0.1], [3, 1, 1, 3], 3) == [0.5, 1, 0.5, 0]
    assert inclusion([0.5, 1, 0.5], [3, 1, 1], 10) == [1, 1, 1]
    with pytest.raises(ValueError):
        inclusion([0.5], [0], 1)


def test_shared_missing_labels_cancel_and_unknowns_still_take_slots():
    items = [
        ((1, 2, 1, 8, 0, 0, 0), Leads(1, 1, 1, 1)),
        ((1, 2, 2, 2, 1, 1, 0), Leads(1, 0, 0, 0.5)),
        ((1, 2, 3, 2, 0, 0, 0), Leads(0, 1, 1, 0.5)),
    ]
    scores = metrics(items, "industry")
    assert scores["shared"] == [10, 0, 0, 10, 2, -1, 2]
    assert scores["industry"] == [10, 1, 0, 9, 0, 0, 0]
    assert scores["uniform"] == [10, 0.5, 0, 9.5, 1, -0.5, 1]


def test_direct_sort_uses_no_future_fields_and_keeps_boundary_ties():
    rows = [
        Candidate(2004, 1, str(j), x, 9, 1020, "30", 1, None, None)
        for j, x in enumerate([0.91, 0.92, 0.92] + [0.99] * 9)
    ]
    rates = {(1020, "30", 1): 10 / 12}
    w = queues(rows, rates)
    assert w == queues([r._replace(crossed=True, substantial=True) for r in rows], rates)
    assert [i.exact for i in w] == [0, 0.5, 0.5] + [1] * 9
    assert all(i.band == 10 / 12 for i in w)


def test_exact_tie_break_preserves_strict_model_order():
    from precision import tiebreak

    rows = [
        Candidate(2004, 1, str(j), x, 9, 1020, "30", 1 if j == 0 else 2, None, None)
        for j, x in enumerate([0.91, 0.92, 0.92] + [0.99] * 9)
    ]
    weights = tiebreak(rows, {(1020, "30", 1): 0.6, (1020, "30", 2): 0.5})
    assert [i.tiebreak for i in weights] == [1, 0, 0] + [1] * 9
    assert [i.exact for i in weights] == [0, 0.5, 0.5] + [1] * 9


def test_baseline_and_contrast_follow_names_not_positions():
    row = ("0101", None, None, 1, 1, 1, 0)
    other = ("0102", None, None, 1, 1, 0, 0)
    items = {(2004, 1): [(row, Sorts(0, 0, 1, 0.5)), (other, Sorts(1, 1, 0, 0.5))]}
    items[2004, 1] += [((str(i), *other[1:]), Sorts(1, 1, 1, 1)) for i in range(9)]
    forward = report(items, baseline="industry", contrast="exact")
    assert forward["scores"]["all"]["exact"]["per_100"][2] == 10
    assert forward["exact_gain_intervals"][0] == [10, 10, 10]
    back = report(items, baseline="exact", contrast="industry")
    assert back["scores"]["all"]["industry"]["per_100"][2] == -10
    assert back["industry_gain_intervals"][0] == [-10, -10, -10]


def test_old_locks_fix_policy_order_and_new_locks_record_it():
    from precision import Controls

    lock = {"decisions": "digest"}
    for name, policies in {
        "leads-lock.json": Leads._fields,
        "threshold-lock.json": Sorts._fields,
        "precision-lock.json": Controls._fields,
    }.items():
        assert bind(lock, name, policies) == lock
        with pytest.raises(ValueError, match="order"):
            bind(lock, name, policies[::-1])
        with pytest.raises(ValueError, match="order"):
            bind(lock, name, (*policies[:-1], "renamed"))
        assert "policies" not in json.loads((HERE / name).read_bytes())
    assert len(UNNAMED) == 3
    assert bind(lock, "later-lock.json", ("a", "b")) == {**lock, "policies": ["a", "b"]}
