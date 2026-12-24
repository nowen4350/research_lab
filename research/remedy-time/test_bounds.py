from copy import deepcopy
from fractions import Fraction as F
from itertools import product

import frame
import pytest
from bounds import ALL, all_pairs, break_count, difference, verdict, window


def test_locked_groups_and_matching():
    s, locked = frame.load()
    assert (s["vehicle_campaigns"], len(s["campaigns"]), len(locked["pairs"])) == (5438, 24, 15)
    data = s["campaigns"]
    a, b = data["24V718"], data["24V456"]
    assert frame.match(a, b)
    assert not frame.match(a, dict(b, population=999))
    assert not frame.match(a, dict(b, received="2024-01-01"))
    assert not frame.match(a, dict(b, make_model_year=[]))
    damaged = deepcopy(s)
    damaged["campaigns"]["24V718"]["ota"] = False
    with pytest.raises(ValueError):
        frame.freeze(damaged)


def test_intervals_and_rule():
    c = dict(received="2024-01-01", notice="2024-01-31", population=100)
    q1 = dict(end="2024-03-31", filed="2024-04-15", done=60, population=100)
    q2 = dict(end="2024-06-30", filed="2024-07-03", done=70, population=100)
    assert window(c, [])[0] == ALL
    assert window(c, [q1, q2], 90) == ((F(3, 5), F(3, 5)), "both")
    assert window(c, [q1, q2], 90, timing="late") == ((F(0), F(3, 5)), "late")
    assert window(c, [q1, q2]) == ((F(3, 5), F(7, 10)), "both")
    assert window(c, [q1, q2], clock="notice") == ((F(7, 10), F(1)), "early")
    assert window(c, [q1, dict(q2, done=50)]) == (ALL, "conflict")
    assert window(c, [dict(q1, done=101)]) == (ALL, "invalid")
    assert window(c, [q1, dict(q2, population=120)])[0] == (F(1, 2), F(7, 10))
    assert window(c, [q1, dict(q2, filed="2024-06-10")])[0] == (F(3, 5), F(1))
    assert verdict(difference((F(4, 5), F(1)), (F(1, 2), F(7, 10)))) == "open"
    assert verdict((0, F(1, 10))) == "fails"
    assert verdict((F(11, 100), F(1, 2))) == "clears"
    assert all_pairs(["clears"] * 6) == "clears"
    assert all_pairs(["clears"] * 5 + ["open"]) == "open"
    assert all_pairs(["open"] * 5 + ["fails"]) == "fails"
    with pytest.raises(ValueError):
        all_pairs([])


def test_integer_allowance():
    cases = 0
    for n, m in product(range(1, 12), repeat=2):
        for a, b in product(range(n + 1), range(m + 1)):
            k = break_count(a, b, n, m)
            brute = next(
                delta
                for delta in range(max(n, m) + 1)
                if F(max(0, a - delta), n) - F(min(m, b + delta), m) <= F(1, 10)
            )
            assert k == brute
            cases += 1
    assert cases == 5929
