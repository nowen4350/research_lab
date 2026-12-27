"""Crossovers, alternative hardware and selective missingness."""

from fractions import Fraction as Q
from itertools import product

import pytest
from execution import OUT, RECEIPTS, build, covered, crossover, failed, needed

from data.evidence import read


def test_reproduction():
    data = build()
    assert data == read(OUT)
    assert len(data["thresholds"]) == 27
    assert len(data["orders"]) == 27
    assert len(data["bounds"]) == 6
    assert [data["orders"]["1/10|" + str(v)][7] for v in (1, 4, 12)] == ["CN", "US", "CN"]
    assert data["orders"]["1/10|12"][8] < data["orders"]["1/10|12"][9]
    assert data["orders"]["0|20"][7] == "open"


def test_annual_comparisons():
    receipt = read(RECEIPTS)
    assert receipt["checked"] == [36, 218]
    cn = receipt["by_location"]["CN"]
    us = receipt["by_location"]["US"]
    for place in (cn, us):
        assert len(place) == 5
        assert Q(place["2025 Q4"]["missing_chips"]) == 0
        assert Q(place["2026 Q2"]["missing_chips"]) > 0
        for stats in place.values():
            for key in ("tenths_H", "tenths_chips", "known_kW"):
                lo, m, hi = stats[key]
                assert 0 < lo <= m <= hi
    for row in build()["timeline"]:
        y, c, u, ch, uh, ratio, hr, relative, *cuts = row
        assert relative == round(c * uh / (u * ch), 6)
        assert 0 < cuts[0] < cuts[1] < cuts[2]
        assert cuts[1] == round(100 * u / ch, 6)
        assert c > u and ratio > 1 and hr > 1 and y >= 2022


def test_full_comparison():
    checked = 0
    for big, small, less, more in product(range(1, 7), repeat=4):
        if small >= big or more <= less:
            continue
        for i in range(6):
            k = Q(i, 5)
            a, b, critical = crossover(big, small, less, more, k)
            assert (a < b) == (k < critical)
            for x in (0, a, max(0, b), max(0, (a + b) / 2), Q(1, 7), Q(1, 3), 2, 5):
                left = covered(big, k, less, x, Q(1))
                right = covered(small, k, more, x, Q(1))
                assert (left < right) == (a < x < b)
                assert (left > right) == (x < a or b < x)
                if k < 1 and x > 0:
                    assert (left - k * big < right - k * small) == (x * less < (1 - k) * small)
                checked += 1
    assert checked == 10800


def test_count_minimum():
    for n, k, w in product(range(80), range(1, 9), range(1, 5)):
        got = needed(n, k, w)
        assert got == min(v for v in range(321) if v % w == 0 and (v // w) * k >= n)
    assert needed(2344856, 24) - needed(2344856, 32) == 195408
    assert needed(408467, 32) == 102120


def test_missing_calls():
    for n0, n1, c, d in [(63, 70, 1088, 359), (72, 73, 1368, 390)]:
        old, hybrid, ratio, worst, lower, saved, tie = failed(n0, c, n1, d, 75, 113)
        assert 0 < hybrid < worst < old and ratio > lower > 1 and saved > 0
        assert failed(n0, c, n1, d, 75, tie)[3] == old
        assert failed(n0, c, n1, d, 75, int(tie) + 1)[3] > old
        for left, right in product(range(0, 114, 5), repeat=2):
            a = Q(c + left * (75 - n0), n0)
            b = Q(d + right * (75 - n1), n1)
            assert a / b >= lower


def test_missing_support():
    for function, args in [
        (covered, (1, 2, 1, 1, 1)),
        (crossover, (2, 1, 1, 0, 0)),
        (failed, (2, 3, 4, 1, 4, 1)),
        (needed, (1, 0)),
    ]:
        with pytest.raises(ValueError):
            function(*args)
