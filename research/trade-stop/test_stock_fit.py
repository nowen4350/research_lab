"""Independent checks for the matrix to inventory decision."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
import stock_fit as m


def test_shift_and_contrast():
    expected = [F(n, 100) for n in (100, 100, 98, 98, 102, 102)]
    for t in (-(10**6), 0, 10**6):
        v = m.witness(F(0), F(t))
        assert m.fitted(v) == expected
        assert v[1] + v[3] == 1
        assert m.loss(v) == F(3, 5000)


def test_excess_cost_is_tight():
    for shift, d in product((-1, 0, 1), range(-150, 151)):
        v = m.witness(F(d, 100000), F(shift))
        assert v[1] + v[3] == 1 + F(d, 100000)
        assert m.loss(v) - m.MIN_LOSS == F(2, 3) * (v[1] + v[3] - 1) ** 2
    for v in product(map(F, range(-2, 3)), repeat=4):
        assert m.loss(v) - m.MIN_LOSS >= F(2, 3) * (v[1] + v[3] - 1) ** 2


def test_missing_link_invalidates_identification():
    # Delete the AX pair. Shift A and Y in opposite directions.
    u = m.witness(F(0))
    v = (u[0] + 1, u[1], u[2], u[3] - 1)
    assert m.fitted(u)[2:] == m.fitted(v)[2:]
    assert m.fitted(u)[:2] != m.fitted(v)[:2]
    assert (u[1] + u[3], v[1] + v[3]) == (1, 0)


def test_compare_direct_polynomials_with_fraction():
    for c, t in product(
        (F(99899, 100000), F(999, 1000), F(1), F(1001, 1000)), (F(i, 100) for i in range(101))
    ):
        z = c * t * t
        u = 945 + 420 * z + 15 * z * z
        d = 10395 + 4725 * z + 210 * z * z + z**3
        hi = c * t * (945 + 105 * z + z * z) / u
        lo = c * t * (10395 + 1260 * z + 21 * z * z) / d
        assert m.convergent(c, t, 5) == hi
        assert m.convergent(c, t, 6) == lo
        assert hi - lo == c**6 * t**11 / (u * d)


def test_cut_has_an_unresolved_grid_point():
    j = m.rate_cut()
    a, b = j["fails"], j["clears"]
    assert (a, b) == (F(99899442, 10**8), F(99899451, 10**8))
    assert F(m.constant(a)) < m.TARGET < F(m.constant(b))
    mid = F(9989945, 10**7)
    assert m.convergent(mid, 1, 6) < m.TARGET < m.convergent(mid, 1, 5)
    with pytest.raises(ValueError):
        m.rate_cut(1)


def test_fit_and_model_failures_are_distinct():
    low = F(999, 1000)
    bad = F(99899, 100000)
    assert m.convergent(bad, 1, 5) < m.TARGET < m.convergent(low, 1, 6)
    assert low - bad == F(1, 100000)
    assert (m.loss(m.witness(bad - 1)) - m.MIN_LOSS) / (
        m.loss(m.witness(low - 1)) - m.MIN_LOSS
    ) == F(10201, 10000)
    assert m.convergent(low, 1, 4) < m.TARGET


def test_numerical_baselines_disagree_on_threshold():
    rate = F(999, 1000)
    assert m.integrate(rate, 8, "rk4") < m.TARGET < m.integrate(rate, 32, "rk4")
    assert m.integrate(F(99899, 100000), 256, "euler") > m.TARGET
    with pytest.raises(ValueError):
        m.integrate(rate, 8, "other")


def test_report_and_invalid_domain():
    assert json.loads(m.RESULTS.read_text()) == json.loads(json.dumps(m.build()))
    for c, t, n in [(F(0), 1, 3), (F(1), -1, 3), (F(1), 1, 0)]:
        with pytest.raises(ValueError):
            m.convergent(c, t, n)
