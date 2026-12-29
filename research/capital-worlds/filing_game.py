"""Private-cost entry, public spillovers and a competing marked count model.

Only the numerical path imports the scientific stack. Arrays have a row per
eligible code. The six states are low, then high, crossed with three activity
multipliers. Fit a Poisson count and its ordered binary marks, once per name.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import lsq_linear, minimize
from scipy.special import expit, gammaln, lambertw, logit, logsumexp

RIDGE = 0.005
Z = np.repeat([0.0, 1.0], 3)
M = np.tile([0.2, 0.6, 2.6], 2)
WEIGHT = np.tile([0.25, 0.50, 0.25], 2)
PROOF = 0.7 * Z
GAIN = 0.1 + 0.9 * Z


@dataclass(frozen=True)
class Rule:
    overlap: float = 0.25
    premium: float = 2.25
    statistical: bool = False
    early: bool = False
    pooled: bool = False


REGIMES = {
    "game": Rule(),
    "separate": Rule(overlap=0),
    "shared": Rule(overlap=1),
    "no_proof": Rule(premium=0),
    "pooled": Rule(premium=0, pooled=True),
    "adverse": Rule(premium=-2.25),
    "mixture": Rule(statistical=True),
    "opening": Rule(early=True),
}


def solve(mass, success, gain, overlap):
    """Return rates and elasticities wrt mass and success, including saturation."""
    raw = 2 * mass * gain * success
    uncapped = lambertw(raw * overlap * success).real / (overlap * success) if overlap else raw
    rate = np.minimum(mass, uncapped)
    b = overlap * rate * success
    cap = uncapped >= mass
    return rate, np.where(cap, 1.0, 1 / (1 + b)), np.where(cap, 0.0, (1 - b) / (1 + b))


def entry(rate, success, gain, overlap):
    return np.minimum(1.0, 2 * gain * success * np.exp(-overlap * rate * success))


@dataclass
class States:
    weight: np.ndarray
    mass: np.ndarray
    rate: np.ndarray
    success: np.ndarray

    def average(self, values):
        return np.sum(values * self.weight, axis=1)

    def opening(self):
        return self.average(-np.expm1(-self.rate))

    def arrival(self):
        return self.average(self.rate * self.success) / self.average(self.rate)

    def award(self):
        return self.average(-np.expm1(-self.rate * self.success))

    def posterior(self, indices, elapsed, previous, *, arrival):
        """Earlier distinct names after the strictly prior calendar share.

        For a random arrival multiply by the Palm factor λ. Powers of elapsed,
        and the Poisson factorial, are common to all six states.
        """
        rate = self.rate[indices]
        power = np.asarray(previous)[:, None] + int(arrival)
        logw = np.log(self.weight[indices]) + power * np.log(rate)
        logw -= np.asarray(elapsed)[:, None] * rate
        return np.exp(logw - logsumexp(logw, axis=1, keepdims=True))


def build(x, p, param, rule):
    prior = 0.5 + np.zeros_like(p) if rule.statistical else p
    weight = WEIGHT * np.where(Z == 1, prior[:, None], 1 - prior[:, None])
    dim = x.shape[1]
    intensity = (x @ param[:dim])[:, None]
    index = (
        np.full_like(intensity, logit(0.20)) if rule.early else (x @ param[dim : 2 * dim])[:, None]
    )
    if rule.statistical:
        intensity = intensity + (Z - 0.5) * param[-2]
        index = index + (Z - 0.5) * param[-1]
    # Guard only outlying line-search steps. Check the final solution separately.
    mass = M * np.exp(np.clip(intensity, -40, 40))
    weak = expit(np.clip(index, -27, 27))
    if rule.statistical:
        success = weak
        ds = success * (1 - success)
        rate, dm, da = mass, np.ones_like(mass), np.zeros_like(mass)
    else:
        verified = expit(np.clip(index, -27, 27) + rule.premium)
        success = (1 - PROOF) * weak + PROOF * verified
        ds = (1 - PROOF) * weak * (1 - weak) + PROOF * verified * (1 - verified)
        rate, dm, da = solve(mass, success, 0.5 if rule.pooled else GAIN, rule.overlap)
    dm = dm * (np.abs(intensity) < 40)
    ds = ds * (np.abs(index) < 27)
    return States(weight, mass, rate, success), (dm, da, ds)


def objective(param, x, p, counts, grants, rule, *, stationarity=False):
    states, (dm, da, ds) = build(x, p, param, rule)
    k, g = counts[:, None], grants[:, None]
    rate, a = states.rate, states.success
    ll = np.log(states.weight) - rate + k * np.log(rate) - gammaln(k + 1)
    if not rule.early:
        ll += g * np.log(a) + (k - g) * np.log1p(-a)
    total = logsumexp(ll, axis=1)
    posterior = np.exp(ll - total[:, None])
    eta_score = posterior * (k - rate) * dm
    gradient = [x.T @ eta_score.sum(axis=1)]
    penalty = param.copy()
    penalty[0] = 0
    if not rule.early:
        mark_score = (g - k * a) / (a * (1 - a))
        benefit_score = posterior * (mark_score + (k - rate) * da / a) * ds
        gradient.append(x.T @ benefit_score.sum(axis=1))
        penalty[x.shape[1]] = 0
        if rule.statistical:
            gradient.append(
                np.array([np.sum(eta_score * (Z - 0.5)), np.sum(benefit_score * (Z - 0.5))])
            )
    value = -total.mean() + RIDGE * (penalty @ penalty) / 2
    grad = -np.concatenate(gradient) / len(x) + RIDGE * penalty
    if stationarity and not rule.statistical:
        # At saturation both one-sided derivatives are legitimate. Find the
        # least-norm convex combination in the box of active components.
        h = 0.5 if rule.pooled else GAIN
        gap = np.log(2 * h * a) - rule.overlap * a * states.mass
        active = np.abs(gap) < 1e-8
        if np.any(active):
            rows, _ = np.nonzero(active)
            b = rule.overlap * rate[active] * a[active]
            sign = np.where(rate[active] == states.mass[active], -1, 1)
            scale = -sign * (posterior * (k - rate))[active] / (len(x) * (1 + b))
            moves = x[rows] * (scale * b)[:, None]
            if not rule.early:
                shift = scale * (b - 1) * ds[active] / a[active]
                moves = np.column_stack((moves, x[rows] * shift[:, None]))
            combo = lsq_linear(moves.T, -grad, bounds=(0.0, 1.0), method="bvls")
            grad += combo.x @ moves
    return value, grad


def optimize(function, init, *, bounds=None, check=None):
    fit = minimize(
        function,
        init,
        method="L-BFGS-B",
        jac=True,
        bounds=bounds,
        options={"maxiter": 1000, "ftol": 1e-14, "gtol": 1e-8, "maxls": 60},
    )
    grad = check(fit.x)[1] if check else fit.jac.copy()
    if bounds and fit.x[-2] == 0 and grad[-2] > 0:
        grad[-2] = 0
    error = float(np.max(np.abs(grad)))
    if not fit.success or not np.isfinite(fit.fun) or not np.isfinite(error):
        raise ValueError(f"Fit failed: {fit.message}, gradient {error}")
    if not check and error > 2e-5:
        raise ValueError(f"Unstable binary fit: {error}")
    return fit.x, {
        "objective": float(fit.fun),
        "max_gradient": error,
        "one_side": float(np.max(abs(fit.jac))),
        "steps": int(fit.nit),
    }


def estimate(x, p, counts, grants, rule):
    dim = x.shape[1]
    starts = [(1.0, -1.5), (2.8, -3.0)]
    bounds = None
    if rule.statistical:
        starts = [(0.5, 0.8), (2, -1.0), (2, 1.0)]
        bounds = [(None, None)] * (2 * dim) + [(0, None), (None, None)]
    seeds = []
    for first, second in starts:
        init = np.zeros(dim if rule.early else 2 * dim + 2 * int(rule.statistical))
        if rule.statistical:
            init[-2:] = first, second
            init[dim] = -1
        else:
            init[0] = first
            if not rule.early:
                init[dim] = second
        seeds.append(init)
    if not rule.early:
        init = seeds[0].copy()
        linear = x.T @ x + len(x) * RIDGE * np.eye(dim)
        init[:dim] = np.linalg.solve(linear, x.T @ np.log(counts + 0.25))
        init[dim : 2 * dim] = binary_fit(x, grants, counts)[0]
        if not rule.statistical:
            init[0] += np.log(3)
            init[dim] -= rule.premium / 4
        seeds.append(init)
    fits = [
        optimize(
            lambda b: objective(b, x, p, counts, grants, rule),
            seed,
            bounds=bounds,
            check=lambda b: objective(b, x, p, counts, grants, rule, stationarity=True),
        )
        for seed in seeds
    ]
    best, selected = min(fits, key=lambda ans: ans[1]["objective"])
    if selected["max_gradient"] > 2e-5:
        raise ValueError(f"Unstable joint fit: {selected}")
    return best, [diag for _, diag in fits]


def binary_fit(x, chosen, weights=None):
    """Grouped binomial when weights are supplied. 'chosen' is a count."""
    if weights is None:
        weights = np.ones(len(x))
    total = weights.sum()
    if not 0 < chosen.sum() < total or np.any(chosen > weights) or np.any(chosen < 0):
        raise ValueError("Empty or inconsistent binary comparison")

    def loss(beta):
        index = x @ beta
        value = (weights @ np.logaddexp(0.0, index) - chosen @ index) / total
        gradient = x.T @ (weights * expit(index) - chosen) / total
        gradient[1:] += RIDGE * beta[1:]
        return value + RIDGE * (beta[1:] @ beta[1:]) / 2, gradient

    init = np.zeros(x.shape[1])
    init[0] = logit(chosen.sum() / total)
    if x.shape[1] == 1:
        return init, {"objective": loss(init)[0], "max_gradient": 0.0, "steps": 0}
    return optimize(loss, init)
