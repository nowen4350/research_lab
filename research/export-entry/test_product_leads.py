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
