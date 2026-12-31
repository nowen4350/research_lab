"""Reconstruct certificates without the generating recurrence and test failure modes."""

import json
from fractions import Fraction as F

import filter_clock as f
import pytest


@pytest.mark.parametrize("k", [0, 1, *f.CASES.values(), 4 * f.GRID])
def test_identity(k):
    p, e = f.witness(k)
    # Independent convolution with 30 k t² (1+t)², minus 31 G p''.
    diff = [0] * (len(p) + 4)
    for degree, coeff in enumerate(p):
        for j, b in enumerate([30, 60, 30], start=2):
            diff[degree + j] += coeff * b * k
        if degree >= 2:
            diff[degree - 2] -= 31 * f.GRID * coeff * degree * (degree - 1)
    assert p[:2] == [f.SCALE] * 2
    assert diff == e and min(diff) >= 0
    assert sum(diff) * f.T <= f.D * p[0]
    # The required degree depends on k. Removing the final term must
    # violate the error test (the zero profile needs only a linear p).
    if k == 0:
        assert p[2:] == [0]
    else:
        prev = p[:-1]
        total_rhs = 120 * k * sum(prev)
        total_lhs = f.D * sum(i * (i - 1) * x for i, x in enumerate(prev))
        assert (total_rhs - total_lhs) * f.T > f.D * prev[0]


def test_horner_reports_outward_endpoints():
    saved = json.loads(f.REPORT.read_text())
    assert saved == f.report()
    f.check_lean(f.LEAN.read_text())
    for name, k in f.CASES.items():
        p, e = f.witness(k)
        for probe in saved["certificates"][name]["variance"]:
            t = F(probe["time"])
            y = sum(x * t**j for j, x in enumerate(p))
            dy = sum(j * x * t ** (j - 1) for j, x in enumerate(p) if j)
            r = dy / y
            assert r == f.ratio(p, t)
            assert (
                F(probe["lower"]) <= 1 / (r + F(sum(e), f.D * p[0])) <= 1 / r <= F(probe["upper"])
            )


def test_adjacent_cutoffs():
    for all_times, start in [(False, 38301809), (True, 303192908)]:
        assert f.find(all_times)[:2] == (start - 1, start)
        assert [f.passes(start + i, all_times) for i in range(-3, 4)] == [False] * 3 + [True] * 4
    k = 303192908
    x = f.crossing(k)
    assert f.weight(k, x - F(1, f.CHECK_DEN)) < F(16, 25) <= f.weight(k, x)
    assert f.weight(k, x) - F(16, 25) < 1 / F(f.T)


def test_hidden_miss_without_horner():
    # Integrate variance itself with classical RK4. No integer witnesses here.
    h = 1 / 1000

    def v(t, p):
        return 1 - 90 / 31 * (t + t * t) ** 2 * p * p

    values = [1.0]
    for i in range(1000):
        t, p = i * h, values[-1]
        a = v(t, p)
        b = v(t + h / 2, p + a * h / 2)
        c = v(t + h / 2, p + b * h / 2)
        d = v(t + h, p + c * h)
        values.append(p + (a + 2 * b + 2 * c + d) * h / 6)
    assert max(values[::250]) < 1.221
    assert 1.25095 < values[348] < 1.250951
    assert not f.passes(3 * f.GRID, True)
    assert f.passes(3 * f.GRID, False)


def test_analytic_limits():
    # Zero sensing, then free diffusion and an exactly flat cap for several switch times.
    p, e = f.witness(0)
    assert not sum(e)
    for i in range(21):
        s = F(i, 20)
        assert f.ratio(p, s) == 1 / (1 + s)
        holding = 1 / (1 + s) ** 2
        assert 1 - holding * (1 + s) ** 2 == 0
        assert (1 - s) * holding == 2 / (1 + s) ** 2 - 1 / (1 + s)
    assert (1 - F(1, 4)) * F(4, 5) ** 2 == F(12, 25)


def test_corrupted_or_ambiguous_input(monkeypatch):
    with pytest.raises(ValueError, match="IntegerCertificates"):
        f.check_lean(f.LEAN.read_text().replace("Above trackHigh", "Below trackHigh", 1))
    with pytest.raises(ValueError, match="false claim"):
        f.audit("trackHigh", 3 * f.GRID)
    with pytest.raises(ValueError, match="crossing"):
        f.crossing(1)
    for k in [-1, 4 * f.GRID + 1]:
        with pytest.raises(ValueError, match="range"):
            f.witness(k)
    monkeypatch.setattr(f, "ratio", lambda *_: f.LIMIT)
    with pytest.raises(ArithmeticError, match="unresolved"):
        f.passes(3 * f.GRID, True)
