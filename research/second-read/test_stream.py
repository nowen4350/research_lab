import pytest
from stream import continuation, online


def test_displacement_ties_and_exhaustion():
    values = continuation([0, 4], 3, 1)
    assert values == [[0.0, 0.0], [0.0, 2.0], [0.0, 3.0], [0.0, 3.5]]
    assert online("abc", {"a": 3, "b": 2, "c": 1}, values, 1) == ["c"]
    assert online("abc", {"a": 4, "b": 8, "c": 9}, values, 1) == ["a"]
    assert online("abc", {}, values, 0) == []


def test_no_displacement():
    assert online("abc", dict(a=-1, b=0, c=2), continuation([3], 3, 3), 3) == ["c"]
    with pytest.raises(ValueError, match="Missing training"):
        continuation([], 3, 3)
