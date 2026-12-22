import pytest
from product_leads import inclusion, metrics


def test_equal_chance_at_boundary_and_small_population():
    assert inclusion([0.5, 1, 0.5, 0.1], [3, 1, 1, 3], 3) == [0.5, 1, 0.5, 0]
    assert inclusion([0.5, 1, 0.5], [3, 1, 1], 10) == [1, 1, 1]
    with pytest.raises(ValueError):
        inclusion([0.5], [0], 1)


def test_shared_missing_labels_cancel_and_unknowns_still_take_slots():
    items = [
        ((1, 2, 1, 8, 0, 0, 0), (1, 1, 1, 1)),
        ((1, 2, 2, 2, 1, 1, 0), (1, 0, 0, 0.5)),
        ((1, 2, 3, 2, 0, 0, 0), (0, 1, 1, 0.5)),
    ]
    scores = metrics(items)
    assert scores["shared"] == [10, 0, 0, 10, 2, -1, 2]
    assert scores["industry"] == [10, 1, 0, 9, 0, 0, 0]
    assert scores["uniform"] == [10, 0.5, 0, 9.5, 1, -0.5, 1]


def test_direct_sort_uses_no_future_fields_and_keeps_boundary_ties():
    from threshold import queues

    rows = [
        (2004, 1, j, x, 9, 2, 0, "30", 1, None, None)
        for j, x in enumerate([0.91, 0.92, 0.92] + [0.99] * 9)
    ]
    rates = {(1020, "30", 1): 10 / 12}
    w = queues(rows, rates)
    assert w == queues([(*r[:-2], True, True) for r in rows], rates)
    assert [i[2] for i in w] == [0, 0.5, 0.5] + [1] * 9
    assert all(i[1] == 10 / 12 for i in w)


def test_exact_tie_break_preserves_strict_model_order():
    from precision import tiebreak

    rows = [
        (2004, 1, j, x, 9, 2, 0, "30", 1 if j == 0 else 2, None, None)
        for j, x in enumerate([0.91, 0.92, 0.92] + [0.99] * 9)
    ]
    weights = tiebreak(rows, {(1020, "30", 1): 0.6, (1020, "30", 2): 0.5})
    assert [i[0] for i in weights] == [1, 0, 0] + [1] * 9
    assert [i[2] for i in weights] == [0, 0.5, 0.5] + [1] * 9
