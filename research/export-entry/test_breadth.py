import json
from itertools import product

import pytest
from breadth import COUNTRIES, RESULT, compare, measure

CODES = {"840101", "840102"}


def sample():
    rows = []
    for c, y in product(COUNTRIES, range(5)):
        # Only the heading persists in the first country.
        a = 100 * (y % 2) if c == "CHN" else 90
        rows += [(c, y, "840101", a), (c, y, "840102", 100 - a), (c, y, "8401", 100)]
    return rows


def test_grouping_is_a_different_question():
    result = measure(sample(), CODES, 0, 5)
    assert result["4/6"]["usd"]["counts"]["1"] == [0, 2]
    assert result["4/4"]["usd"]["counts"]["1"] == [1, 1]
    assert result["4/6"]["bps"]["counts"]["100"] == [0, 2]


def test_missing_and_group_mismatch():
    rows = [x for x in sample() if x != ("CHN", 0, "840101", 0)]
    result = measure(rows, CODES, 0, 5)
    assert result["4/6"]["complete_pairs"] == 1
    assert result["4/6"]["missing"] == [1, 0]
    with pytest.raises(ValueError, match="Group mismatch"):
        measure(rows[1:], CODES, 0, 5)
    with pytest.raises(ValueError, match="Repeated"):
        measure(rows * 2, CODES, 0, 5)
    with pytest.raises(ValueError, match="No positive"):
        measure([], CODES, 0, 5)


def test_every_positive_cutoff_by_endpoints():
    for values in product(range(4), repeat=4):
        a, b = values[:2], values[2:]
        comparison = compare(a, b, range(1, 5))
        for t in range(1, 5):
            assert comparison["counts"][str(t)] == [sum(x >= t for x in v) for v in (a, b)]
        assert ("USA" not in comparison["endpoint_wins"]) == all(
            x >= y for x, y in comparison["counts"].values()
        )


def test_reported_aggregate():
    result = json.loads(RESULT.read_text())
    assert result["countries"] == ["CHN", "USA"]
    assert result["rows"] == 53259 and len(result["windows"]) == 12
    latest = result["windows"]["2024/6"]
    assert latest["complete_pairs"] == 742 and latest["codes"] == 762
    assert latest["usd"]["counts"]["100000000"] == [460, 296]
    assert latest["bps"]["counts"]["10"] == [123, 152]
