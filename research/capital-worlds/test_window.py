"""Cycle bounds against direct enumeration and prefix promises against tiny plans."""

from fractions import Fraction as Q
from itertools import product

import pytest
from carry import promise
from window import backup, pack, solve, unpack, verify


def exhaustive(c, d, s):
    n = len(c)
    bounds = [Q(sum(c), n)]
    if s:
        bounds.append(Q(100 * min(c), s))
    for i, j in product(range(n), range(1, n + 1)):
        active = 100 * j - d * (100 - s)
        if active > 0:
            bounds.append(Q(100 * sum((c + c)[i : i + j]), active))
    return min(bounds)


def test_all_small_profiles():
    count = 0
    for n in range(1, 6):
        for c in product(range(3), repeat=n):
            for d, s in product((0, 1, 2, 6), (0, 25, 50, 100)):
                u, v, *_ = solve(c, d, s)
                assert Q(u, v) == exhaustive(c, d, s)
                count += 1
    assert count == 5808


def test_urgent_and_wrap_cut():
    a = solve([0, 6, 6, 0], 1, 0)
    assert a[0] == 0 and a[4:7] == ["window", 3, 2]
    assert solve([1, 9, 9, 1], 10, 50)[:2] == [2, 1]
    assert solve([1, 9, 9, 1], 10, 0)[:2] == [5, 1]
    assert solve([9, 9, 1, 1], 10, 0)[:2] == [5, 1]


def test_tampered_schedule():
    c = [1, 1, 4, 1]
    good = solve(c, 1, 0)
    for i in (0, 1, 2, 3, 5, 6, 7):
        changed = good.copy()
        changed[i] += 3
        with pytest.raises(ValueError):
            verify(c, 1, 0, changed)
    for args in (([], 1, 1), ([0], -1, 1), ([-1, 0], 1, 0), ([2, 4], 1, 120)):
        with pytest.raises(ValueError):
            solve(*args)


def test_pack_and_immediate_power():
    c = [3, 4, 4, 1, 4]
    assert unpack({"full": 4, "supply": pack(c)}) == c
    assert backup(c, 4, 75) == [75, 200, 200, 1]
    with pytest.raises(ValueError):
        unpack({"full": 4, "supply": [[1, 6]]})


def dispatch(profile, q, share, d):
    fixed = share * q // 100
    choices = {0}
    for cap in profile:
        if cap < fixed:
            return False
        choices = {
            x + q - served
            for x in choices
            for served in range(fixed, min(x + q, cap) + 1)
            if x + q - served <= d * (q - fixed)
        }
    return bool(choices)


def test_prefix_against_all_legal_actions():
    count = 0
    for c in product(range(4), repeat=4):
        for q, s, d in product((0, 2, 4), (0, 50, 100), (0, 1, 2)):
            assert bool(promise(c, q, s, d)[0]) == dispatch(c, q, s, d)
            count += 1
    assert count == 6912
    assert promise([0], 1, 0, 1)[0] == 1  # allowed at the end
    assert solve([0], 1, 0)[0] == 0  # cannot repeat
