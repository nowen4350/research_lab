import pytest
from reader_queue import Record, choose, estimates, folds, summarize


def record(reader, film, miss=0, extra=0):
    return Record(reader, film, (False, True), (False, True, 0, 4), reader, miss, extra, 1.0)


def test_no_peer_or_film_leakage():
    target = record("a", 1)
    duplicate = record("b", 1, miss=1)
    clean = record("b", 2, extra=-1)
    first, training = next(folds([target, duplicate, clean]))
    assert first == [target] and training == [clean]
    row, miss, extra = next(estimates(first, training, {clean: 1}))
    assert row == target and miss == 0
    assert extra == pytest.approx((-1 - 20 / 21) / 21)
    assert list(estimates(first, [], {})) == [(target, 0, 0)]
    with pytest.raises(ValueError):
        next(folds([target, target]))


def test_penalty_changes_order_and_counts_harm():
    a = record("a", 1, miss=1)
    b = record("b", 2, extra=-1)
    queue = [(a, 0.1, 0), (b, 0, 0.2)]
    assert choose(queue, 1)[0][1] == b
    assert choose(queue, 3)[0][1] == a
    scores = summarize([a, b], 3, 0.2)
    assert scores["corrected"] == scores["reversed"] == 1
    assert scores["net"] == 1.6
