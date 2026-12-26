from itertools import product

import pytest
from diversion import gain, gaps
from paired_exports import bounds


def test_growth_is_by_origin_and_existing_stock_is_separate():
    r = dict(target=100, outside=80, b={"a": 10, "b": 40}, c={"a": 30, "b": 10})
    assert gain(r["b"], r["c"], ["a", "b"]) == 20
    assert gaps([r], ["a", "b"], 0, 80)["below"] == 0
    assert gaps([r], ["a", "b"], 50)["median_gap_pct"] == 30
    assert gaps([r], ["a", "b"], 100, whole=True)["median_gap_pct"] == 60


def test_capacity_is_spent_once_and_equality_still_recovers_half():
    # Compare the cheapest losses first with every allocation to three overlapping lines.
    for margins in product(range(4), repeat=3):
        rows = [dict(gain=2, margin=m) for m in margins]
        for q in range(8):
            result = bounds(rows, q)
            minimum = min(
                sum(2 * d <= m for d, m in zip(split, margins, strict=True))
                for split in product(range(3), repeat=3)
                if sum(split) <= q
            )
            assert result == dict(gain=6, ceiling=min(q, 6), still_half=minimum)


def test_reject_nonpivotal_or_missing_cases():
    for rows in ([], [dict(gain=1, margin=2)], [dict(gain=4, margin=-1)]):
        with pytest.raises(ValueError):
            bounds(rows, 10)
