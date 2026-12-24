from fractions import Fraction as F
from itertools import product

import daily_diagnostics as d
import pytest
from daily_predict import ONE, RATES, replay
from daily_score import physical


def test_price_crossings():
    # Competing rates with a realized tie strictly inside a price interval.
    fit = {
        "averaged": (F(10), F(6), F(4), F(0)),
        "replayed": (F(0),) * 4,
        "constant": (F(4), F(4), F(4), F(4)),
    }
    case = (F(3), F(2), F(1), F(0))
    bands = d.sweep([(fit, case)])["bands"]
    assert len(d.band_winners(bands, F(3))) == 3
    assert d.band_winners(bands, F(0)) == ["averaged"]
    assert d.band_winners(bands, F(24)) == list(d.RULES)
    for j in range(241):
        p = F(j, 10)
        result = {}
        for k, row in fit.items():
            i = min(range(4), key=lambda i: row[i] + p * F(RATES[i] - ONE, ONE))
            result[k] = case[i] + p * F(RATES[i] - ONE, ONE)
        assert d.band_winners(bands, p) == [
            k for k, v in result.items() if v == min(result.values())
        ]
    with pytest.raises(ValueError):
        d.sweep([])


def test_accounting_and_bounds():
    n = 0
    for a, b, c, e in product(range(4), repeat=4):
        work, power = [a * ONE] + [0] * 22 + [b * ONE], [c * ONE] + [0] * 22 + [e * ONE]
        evidence = d.stress(work, power)
        assert evidence["short"] == max(0, a + b - c - e)
        for p in RATES:
            assert replay(work, power, p) == physical(work, power, p)
            n += 1
    assert n == 1024


def test_interaction_changes_sign():
    power = [10 * ONE] + [0] * 23
    later = [0] * 23 + [10 * ONE]
    a, b = (d.stress(w, power) for w in (later, power))
    result = d.interaction([a, b])
    assert (result["positive"], result["negative"], result["zero"]) == (1, 1, 0)
    # Work arriving at the end can use four units at most without a larger store.
    assert d.interaction([a])["difference"] == 10 - 4
    # When work is ready immediately, either change recovers the same spilled energy.
    assert d.interaction([b])["difference"] == -(10 - 1.25 - 4)
