"""Explicit scientific exercise, outside ordinary pytest discovery."""

import numpy as np
import pytest
from objection_game import equilibrium, objective, pivotal
from objection_lock import fp
from scipy.special import expit


@pytest.mark.parametrize("gain", [0.0, 1.3, 2.0])
def test_implicit_gradient(gain):
    rng = np.random.default_rng(232)
    n = 47
    x = rng.normal(size=(3 * n, 12))
    x[:, :3] = np.tile(np.eye(3), (n, 1))
    y = rng.integers(0, 2, size=(n, 3))
    b = rng.normal(size=12)
    offset = -np.log1p(rng.random((n, 3)))

    def f(z):
        return objective(z, x, y, gain, offset)

    cost, grad = f(b)
    assert cost > 0
    for e, g in zip(1e-5 * np.eye(12), grad, strict=True):
        assert (f(b + e)[0] - f(b - e)[0]) / 2e-5 == pytest.approx(g, abs=1e-6)


def test_equilibrium_response_order():
    rng = np.random.default_rng(708)
    z = np.concatenate((rng.normal(size=(400, 3)) * 6, np.zeros((1, 3))))
    u, p, err = equilibrium(z, 2)
    assert err < 1e-12
    assert np.max(np.abs(expit(z + 2 * (pivotal(p) - 1)) - p)) < 1e-12
    assert np.all(p <= expit(z) + 1e-15)
    np.testing.assert_allclose(u[-1], u[-1, 0])
    dev = z.copy()
    dev[:, 1] += 0.3
    _, q, _ = equilibrium(dev, 2)
    assert np.all(q[:, 1] >= p[:, 1] - 1e-10)
    assert np.all(q[:, 0] <= p[:, 0] + 1e-10)
    assert np.all(q[:, 2] <= p[:, 2] + 1e-10)
    with pytest.raises(ValueError):
        equilibrium(z, 3)


def test_committed_array_order():
    a = np.array([[1, 0, 2], [0, 3, 0]], dtype=float)
    assert fp(a) != fp(a[::-1]) != fp(a.ravel())
    assert fp(a) == fp(a.astype(">f8"))
