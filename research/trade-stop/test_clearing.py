import json
from fractions import Fraction as F
from itertools import product

import clearing as market
import pytest


def test_sharp_interval():
    count = 0
    for p in product(range(3), repeat=6):
        steps = list(zip(p[::2], p[1::2], strict=True))
        m, d = sum(p[::2]), sum(p[1::2])
        v = market.timeline(steps)
        assert market.keep(m, d) <= v <= m
        if m:
            e = 1 / v - F(1, m)
            assert market.timeline([(0, d - e), (m, e)]) == v
        count += 1
    assert count == 729


def test_prices_against_direct_best_responses():
    count = 0
    for n in range(1, 4):
        for w in product(range(4), repeat=n):
            for v in range(1, 6):
                res = market.prices(v, w)
                if res:
                    a, p = res
                    assert market.demands(v, w, p, a)
                    assert (v, *w)[a] == max(v, *w)
                else:
                    assert not any(
                        market.demands(v, w, p, a)
                        for p in product(range(6), repeat=n)
                        for a in range(n + 1)
                    )
                count += 1
    assert count == 420


def test_losing_bid_and_timing():
    assert market.prices(3, (2, 2)) is None
    assert market.prices(3, (2, 1)) == (0, (2, 1))
    assert market.timeline([(0, F(1, 12)), (6, F(1, 12))]) == 4
    assert market.prices(4, (2, 2)) == (0, (2, 2))
    assert market.prices(1, (3, 2)) == (1, (1, 0))


def test_saved_trace():
    trace = json.loads(market.TRACE.read_text())
    market.audit(trace)
    trace["samples"]["lean"]["ns"].pop()
    with pytest.raises(ValueError):
        market.audit(trace)


def test_reject_negative():
    with pytest.raises(ValueError):
        market.timeline([(1, -1)])
    with pytest.raises(ValueError):
        market.timeline([(-1, 0)])
    with pytest.raises(ValueError):
        market.prices(0, (2, 2))
