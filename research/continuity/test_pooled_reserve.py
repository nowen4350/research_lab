from fractions import Fraction as F
from itertools import combinations, product

from pooled_reserve import predict, reserve


def test_peer_exclusion_and_missing_data():
    data = [
        (2001, "a", 1, False, False, 1),
        (2002, "a", 1, False, False, None),
        (2002, "b", 1, False, False, 0),
        (2003, "b", 2, False, False, 1),
        (2015, "a", 1, False, False, 0),
        (2020, "a", 1, False, False, 1),
    ]
    out = list(predict(data, False))
    assert len(out) == 2
    for _, _, scores, n in out:
        assert n == [1]
        assert scores["partial2"] == [F(5, 9)]
        assert scores["local"] == [F(2, 3)]
        assert scores["pooled"] == [F(1, 2)]


def test_new_country_and_stratification():
    data = [(1999, "b", 1, False, True, 1), (2017, "a", 1, False, False, None)]
    _, _, plain, _ = next(predict(data, False))
    _, _, split, _ = next(predict(data, True))
    assert plain["partial40"] == [F(2, 3)]
    assert split["partial40"] == [F(1, 2)]


def test_reserve_matches_enumeration():
    for scores in product((F(0), F(1, 3), F(1)), repeat=4):
        for k in range(1, 5):
            x = reserve(scores, k)
            assert sum(x) == k
            assert sum(v * p for v, p in zip(x, scores, strict=True)) == max(
                sum(b) for b in combinations(scores, k)
            )
    assert reserve([F(1, 2)] * 3, 1) == [F(1, 3)] * 3
