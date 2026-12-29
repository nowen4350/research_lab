from fractions import Fraction as F
from itertools import product

import converter as c


def test_menu():
    assert c.build()["populations"] == [[3, 4], [2, 4], [2, 3], [2, 3, 4]]
    for rev, fast, small, k in product((False, True), (False, True), (False, True), range(4)):
        assert c.accept(rev, fast, small, k) == (rev and fast and small and k >= 2)


def test_sensitivity():
    boundary = F(378, 515) / (c.FAST[0] / 5)
    assert c.accept(True, True, True, 2, boundary)
    assert not c.accept(True, True, True, 2, boundary - F(1, 10**6))
    assert c.accept(True, True, True, 3, F("3.9"))
    assert not c.accept(True, True, True, 2, F("3.9"))
    assert not c.accept(True, True, False, 3, F(100))


def test_corners():
    rows = c.variants(True, True)
    assert len(rows) == 32
    assert max(x["charge"] for x in rows) == F(378, 515)
    assert min(x["valley"] for x in rows) > 0
    assert max(x["valley"] for x in rows) < F("2.9")
    assert c.corner(F(8), F("12.5"), F("1.2"), F(12), F("1.2"))["valley"] > F("2.9")


def test_via_grid():
    # Independent integer-mil check, including the closest points along each edge.
    r = c.build()["positions_mil"]
    a, b = r["original"]
    points = [
        (x, y)
        for x in range(a - 64, a + 65)
        for y in range(b - 64, b + 65)
        if max(abs(x), abs(y)) >= 262
    ]
    assert len(points) > 0
    assert [(x, y) for x, y in points if (x - a) ** 2 + (y - b) ** 2 <= r["move"] ** 2] == [
        tuple(r["selected"])
    ]
