import pytest
from transfer_distance import levels, predict


def test_whole_country_removed_at_every_level():
    keys = levels(7, 2, 1)
    same = {k: (50, 50, 1) for k in keys}
    other = {k: (50, 0, 0) for k in keys}
    mixed = {k: (100, 50, 1) for k in keys}
    for target in (1, 2):
        assert predict(mixed, same, keys, target) == predict(other, {}, keys, target) == (0,) * 5
        with pytest.raises(ValueError, match="No earlier"):
            predict(same, same, keys, target)


def test_industry_split_and_shared_adjustment():
    keys = levels(1, 2, 3)
    history = {k: (100, 50, 20) for k in keys[:2]}
    history[keys[3]] = (50, 50, 20)
    history[keys[2]] = (50, 0, 0)
    assert predict(history, {}, keys, 1) == pytest.approx((0.5, 0.25, 0.75, 0.25, 0.375))
    assert predict(history, {}, keys, 2) == pytest.approx((0.2, 0.1, 0.3, 0.1, 0.15))
