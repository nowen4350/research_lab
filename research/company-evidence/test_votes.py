from itertools import product

import pytest
from votes import audit


def test_two_errors_can_disagree():
    r = audit([("a", "b", "c", None), ("a", None, None, None), ("a", "a", None, "a")])
    assert r["two_or_more_errors"] == 1
    assert r["scores"]["majority"] == dict(right=1, wrong=0, defer=2)
    assert r["scores"]["unanimous"]["defer"] == 3


def test_independence():
    outcomes = list(product("ab", repeat=3))
    r = audit(("a", *votes) for votes in outcomes)
    assert r["independent_marginal_expectation"] == r["two_or_more_errors"] == 4
    assert r["scores"]["unanimous"]["wrong"] == 1
    with pytest.raises(ValueError):
        audit([])
