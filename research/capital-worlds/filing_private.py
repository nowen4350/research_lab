"""Independent applicant difficulties in the same market, with public spillovers."""

from dataclasses import dataclass

import numpy as np
from filing_game import RIDGE, WEIGHT, M, States, binary_fit, optimize
from scipy.optimize import lsq_linear
from scipy.special import expit, gammaln, lambertw, logsumexp

H = np.array([0.1, 1.0])
RHO = 0.25


@dataclass
class MarketLaw:
    states: States
    high: np.ndarray
    error: float


def equilibrium(potential, a, rho=RHO):
    """Success intensity conditional on market activity.

    The low cutoff cannot exceed one. There are just two candidate solutions,
    according to whether the high type saturates. The lower one is feasible.
    """
    product = potential * a
    uncapped = 2 * product * a * H

    def root(A, B):
        return B + (lambertw(rho * A * np.exp(-rho * B)).real / rho if rho else A)

    raw = root(uncapped.sum(axis=-1), 0.0)
    limit = root(uncapped[..., 0], product[..., 1])
    g = np.minimum(raw, limit)
    threshold = 2 * H * a * np.exp(-rho * g[..., None])
    rate = potential * np.minimum(1.0, threshold)
    return rate, threshold


def build(x, p, param):
    dim = x.shape[1]
    eta = x @ param[:dim]
    xi = x @ param[dim:]
    index = np.clip(xi, -27, 27)[:, None, None]
    value = expit(index)
    verified = expit(index + 2.25)
    proof = np.array([0.0, 0.7])
    a = value * (1 - proof) + verified * proof
    b = (value * (1 - value) * (1 - proof) + verified * (1 - verified) * proof) / a
    share = np.column_stack((1 - p, p))
    potential = np.exp(np.clip(eta, -40, 40))[:, None, None] * M[None, :3, None] * share[:, None, :]
    rate, cutoff = equilibrium(potential, a)
    count = rate.sum(axis=-1)
    grant = (rate * a).sum(axis=-1)
    implied = np.minimum(1.0, 2 * H * a * np.exp(-RHO * grant[..., None]))
    err = float(np.max(np.abs(implied - rate / potential)))
    prob = np.broadcast_to(WEIGHT[:3], count.shape)
    law = MarketLaw(
        States(prob, potential.sum(axis=-1), count, grant / count), rate[..., 1] / count, err
    )
    return law, (rate, a, b, cutoff, eta, xi)


def scores(rate, a, b, uncapped, k, g):
    """Two derivatives of -Lambda + g log G + (k-g) log (Lambda-G)."""
    grant = rate * a
    G = grant.sum(axis=-1)
    refuse = (rate * (1 - a)).sum(axis=-1)
    den = 1 + RHO * (grant * uncapped).sum(axis=-1)
    free = rate * uncapped
    dG = G / den
    dX = (grant * b * (1.0 + uncapped)).sum(axis=-1) / den
    dL = rate.sum(axis=-1) - RHO * free.sum(axis=-1) * dG
    dY = (free * b).sum(axis=-1) - RHO * free.sum(axis=-1) * dX
    reject_score = (k - g) / refuse
    d_count = reject_score - 1
    d_grant = g / G - reject_score
    return (d_count * dL + d_grant * dG, d_count * dY + d_grant * dX)


def objective(param, x, p, counts, grants, *, stationarity=False):
    law, data = build(x, p, param)
    rate, a, b, cutoff, eta, xi = data
    k = counts[:, None]
    g = grants[:, None]
    L = law.states.rate
    G = (rate * a).sum(axis=-1)
    D = (rate * (1 - a)).sum(axis=-1)
    ll = np.log(law.states.weight) - L + g * np.log(G) + (k - g) * np.log(D) - gammaln(k + 1)
    total = logsumexp(ll, axis=1)
    factor = -np.exp(ll - total[:, None]) / len(x)
    uncapped = cutoff < 1
    grads = scores(rate, a, b, uncapped, k, g)
    penalty = param.copy()
    penalty[[0, x.shape[1]]] = 0.0
    parts = [
        x.T @ ((factor * v).sum(axis=1) * mask)
        for v, mask in zip(grads, (abs(eta) < 40, abs(xi) < 27), strict=True)
    ]
    gradient = np.concatenate(parts) + RIDGE * penalty
    if stationarity:
        active = abs(cutoff[..., 1] - 1) < 1e-8
        if active.any():
            alt = uncapped.copy()
            alt[..., 1][active] = ~alt[..., 1][active]
            changed = scores(rate, a, b, alt, k, g)
            idx = np.nonzero(active)[0]
            dirs = np.column_stack(
                [
                    x[idx] * (factor * (w - v))[active, None]
                    for v, w in zip(grads, changed, strict=True)
                ]
            )
            mix = lsq_linear(dirs.T, -gradient, bounds=(0.0, 1.0), method="bvls")
            gradient += mix.x @ dirs
    return -total.mean() + RIDGE * (penalty @ penalty) / 2, gradient


def fit_private(x, p, k, g):
    dim = x.shape[1]
    initial = []
    for first, second in ((1.0, -1.5), (2.8, -3.0)):
        init = np.zeros(2 * dim)
        init[0], init[dim] = first, second
        initial.append(init)
    warm = np.linalg.solve(x.T @ x + len(x) * RIDGE * np.eye(dim), x.T @ np.log(k + 0.25))
    warm[0] += np.log(3)
    start = binary_fit(x, g, k)[0]
    start[0] -= 2.25 / 4
    initial.append(np.concatenate([warm, start]))
    fits = [
        optimize(
            lambda b: objective(b, x, p, k, g),
            seed,
            check=lambda b: objective(b, x, p, k, g, stationarity=True),
        )
        for seed in initial
    ]
    winner, details = min(fits, key=lambda item: item[1]["objective"])
    if details["max_gradient"] > 2e-5:
        raise ValueError(f"Unstable heterogeneous fit: {details}")
    law, (*_, eta, xi) = build(x, p, winner)
    if law.error > 1e-12 or np.any(abs(eta) >= 40) or np.any(abs(xi) >= 27):
        raise ValueError("Failed heterogeneous equilibrium")
    return winner, [d for _, d in fits]
