import math
from fractions import Fraction

import pytest
from rare import DRAWS, Context, actions, allowed, bound, contexts, mismatch
from rare_score import changes, evaluate


def test_probability_and_exact_threshold():
    for _, rows in contexts():
        assert sum(r.weight for r in rows) == 1
        for row in rows:
            for p in [1, 15, 50]:
                dist = actions(row, p)
                assert sum(map(sum, dist.values())) == 1
                assert max(map(abs, changes(row, p))) <= mismatch(row, p)
        threshold = math.ceil(math.log(0.05 / len(rows)) / math.log(0.99))
        for n in [threshold - 1, threshold]:
            assert allowed(len(rows), n) == (bound(len(rows), n) <= 0.01) == (n == threshold)


def test_audit_failure_is_union_not_average():
    r = Context(Fraction(1, 2), 2, {"negative": [1, 0]}, "negative")
    assert mismatch(r, 50) == Fraction(1, 40)
    assert changes(r, 50) == (0, Fraction(-1, 40))
    failure, count, ticks, wrong, unresolved = evaluate([r, r], [3, 6], 1, 50, 64)
    assert count == 3
    assert failure == pytest.approx(1 - (1 - 0.9995**64) ** 2)
    assert ticks == pytest.approx(4 / DRAWS)
    assert wrong == 0
    assert unresolved == pytest.approx(-2 / (40 * DRAWS))
