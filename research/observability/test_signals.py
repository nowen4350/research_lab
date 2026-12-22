from itertools import combinations

import pytest
from imaging import predict, score
from portfolios import top
from signals import paths, queue, risks


def test_consistent():
    ratios = {(a, b): 1.02 ** (b - a) for a, b in combinations(range(2021, 2026), 2)}
    gap, flip = paths(ratios)
    assert gap < 1e-10 and not flip
    ratios[2021, 2025] = 0.9
    assert paths(ratios)[1]


def test_information():
    base = risks(dict(exports=6, imports=1))["risk"]
    narrow = risks(dict(exports=6, imports=1, emissions=32))["risk"]
    assert base["other"] == base["prior"] > base["load"]
    assert narrow["load"] == narrow["prior"] > narrow["other"] == 0
    with pytest.raises(ValueError):
        risks(dict(load=-1))


def test_queues():
    assert queue(1300, 0, 0.2) == [0, 0]
    assert queue(1300, 0.01, 0) == [0, 0]
    assert queue(1300, 0.01, 0.2)[1] > 0
    assert queue(1000, 0.01, 0.2)[0] > 0


def test_rates():
    pred = predict({"a": 100})
    assert pred["a"][3] == pytest.approx(100 * 1.01**10)
    assert score(pred, {"a": 110})[3]["better"] == 1
    with pytest.raises(ValueError):
        score(pred, {"b": 110})


def test_ties():
    assert top({"b": 3, "a": 3, "c": 1}) == "a"


def test_inventory_sign():
    from metal import reconcile

    rows = [(1, 1, 1, 1, 1, 9, 1, 2), (2, 5, 1, 2, 1, 10, 2, 5)]
    assert reconcile(rows) == [[2, 5, 3, 5]]
