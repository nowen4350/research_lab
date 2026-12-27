"""Analytic checks under alternative technologies and service choices."""

from fractions import Fraction as Q
from itertools import product
from math import isclose, log

import pytest
from reproduction import HERE, TARGET, best, cutoff, harmonic, rate, stock, summarize, trade

from data.evidence import read


def test_endpoint():
    result = summarize(read(HERE / "transition.json"), read(HERE / "assurance.json"))
    assert result == read(TARGET)
    assert len(result["certificates"]) == 9
    assert len(result["minimum"]) == 18
    choices = result["half_delivery"]
    assert choices[0][-1] == choices[3][-1] == 0
    assert choices[1][-1] > 1.59 and choices[2][-1] > choices[1][-1]
    assert result["assurance"]["41/100|1"] == 0
    assert result["assurance"]["21/50|1"] > 0.994


def test_two_rates():
    for i, j in product(range(41), repeat=2):
        u, v = Q(i, 40), Q(j, 40)
        g = rate(u * v)
        assert 1.2 <= g <= 2
        assert (g > 1.2) == (6 * u * v > 1)
        if g == 1.2:
            assert u * v * (6 - g) * (3 - g) <= g * g + 1e-12
            continue
        # Make only M at F and H at U. Excess production must deliver
        # enough of each component for the other region's gross additions.
        z = u * (6 - g) / g
        assert isclose(v * (3 - g) * z, g, abs_tol=1e-12)
        reversed_trade = trade(v, u)
        forward = trade(u, v)
        assert forward["value_U_to_F"] == reversed_trade["value_U_to_F"]
        assert forward["rate"] == reversed_trade["rate"]
        assert isclose(
            forward["physical_U_to_F"] / reversed_trade["physical_U_to_F"],
            float(u / v),
            rel_tol=1e-8,
        )


def test_new_service():
    for p in range(1, 60):
        for n in range(16):
            actual = stock(Q(1, p), n)
            assert actual <= 1 + n * p
            first = p.bit_length()
            level = 2 ** min(first, n)
            assert actual == level + max(n - first, 0) * p
            assert (actual == 2**n) == (2**n <= 2 * p)
    for i, n in product(range(10), range(20)):
        a = Q(1) + Q(i, 5)
        assert stock(Q(1), n, a) == 1 + sum(min(a, Q(2)) ** j for j in range(n))
        assert stock(0, n, a) == 2**n


def test_service_frontier():
    for i, j, h in product(range(6), range(1, 9), range(1, 8)):
        s, g, d = Q(i, 5), Q(j, 3), Q(h, 8)
        f, w = best(s, g, d)
        assert 0 < f <= 1 and w == max(s, d * (s + g)) and w + g * f == s + g
        value = (1 - d) * log(f) + d * log(w)
        for k in range(1, 41):
            x = Q(k, 40)
            nxt = s + g * (1 - x)
            if nxt:
                assert (1 - d) * log(x) + d * log(nxt) <= value + 1e-12


def test_turnaround():
    for j in range(12):
        d = Q(j, 80)
        fm, fh, um, uh = tuple(x + d for x in [Q(1, 6), Q(2, 3), Q(1, 2), Q(1, 3)])
        assert fm + fh == um + uh
        G = Q(9, 10) + harmonic([fm, fh]) / 10
        for n in range(1, 25):
            assert cutoff(d, n) == G ** (2 * n) / ((fh / uh) * (um / fm))
    for n in range(1, 60):
        assert (cutoff(Q(1, 4000), n) < cutoff(Q(1, 4), n)) == (n <= 8)
        assert (cutoff(0, n) <= 1) == (n <= 45)


def test_exclusions():
    for function, args in [
        (cutoff, (0, 0)),
        (cutoff, (0, 1, 0)),
        (stock, (-1, 2)),
        (stock, (1, 2, Q(1, 2))),
        (best, (1, 0, 1)),
        (best, (1, 1, 0)),
        (harmonic, ([0, 0],)),
        (harmonic, ([],)),
        (rate, (-1,)),
    ]:
        with pytest.raises(ValueError):
            function(*args)
