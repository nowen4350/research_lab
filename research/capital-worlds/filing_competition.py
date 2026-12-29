"""Exploratory stress tests after opening the status indexes.

Can the apparent posting win survive alternative links or counts without any
agency response? Can the fitted number of participating names travel too?
"""

import numpy as np
from filing_game import RIDGE, WEIGHT, M, binary_fit, optimize
from filing_metrics import loss, score
from filing_predict import design
from scipy.special import digamma, expit, gammaln, logsumexp
from scipy.stats import nbinom, poisson


def gamma_poisson(logmean, shape, k):
    total = np.logaddexp(np.log(shape), logmean)
    return (
        gammaln(k + shape)
        - gammaln(shape)
        - gammaln(k + 1)
        + shape * (np.log(shape) - total)
        + k * (logmean - total)
    )


def count_objective(param, x, k):
    b, xi = param[:-1], param[-1]
    logmean = x @ b
    shape = np.exp(np.clip(xi, -8, 8))
    prob = expit(logmean - np.log(shape))
    value = -gamma_poisson(logmean, shape, k).mean() + RIDGE * (b[1:] @ b[1:]) / 2
    gradient = x.T @ ((k + shape) * prob - k) / len(k)
    gradient[1:] += RIDGE * b[1:]
    shape_score = shape * (
        digamma(k + shape)
        - digamma(shape)
        + np.log(shape)
        + 1
        - np.logaddexp(np.log(shape), logmean)
        - (k + shape) * (1 - prob) / shape
    )
    return value, np.append(gradient, -shape_score.mean() * int(abs(xi) < 8))


def cloglog(beta, x, y, *, frailty):
    """Binary loss with Poisson entry. Optionally share the game's activity offsets."""
    logmean = x @ beta
    rate = np.exp(np.clip(logmean, -25, 25))[:, None]
    mass = M[:3] if frailty else np.array([1.0])
    logw = np.log(WEIGHT[:3]) if frailty else np.array([0.0])
    logzero = logsumexp(logw - rate * mass, axis=1)
    shifted = np.exp(logw - rate * mass - logzero[:, None])
    slope = -np.sum(shifted * rate * mass, axis=1)
    prob = -np.expm1(logzero)
    likelihood = np.where(y, np.log(prob), logzero)
    dlog = np.where(y, -np.exp(logzero) / prob, 1.0) * slope
    gradient = -(x.T @ (dlog * (abs(logmean) < 25))) / len(y)
    gradient[1:] += RIDGE * beta[1:]
    return -likelihood.mean() + RIDGE * (beta[1:] @ beta[1:]) / 2, gradient


def count_comparison(sample, pmf, mu, variance):
    """Lower-tail probability only under independent product groups and a fixed fit."""
    total = int(sample.counts.sum())
    lower = np.array([1.0])
    for row in pmf:
        lower = np.convolve(lower, row)[: total + 1]
    if not 0 <= lower.sum() <= 1 + 1e-10:
        raise ValueError("Invalid conditional count tail")
    observed = pmf[np.arange(len(pmf)), sample.counts]
    if np.any(observed <= 0):
        raise ValueError("Unsupported count")
    return {
        "expected": mu.sum(),
        "sd_independent": np.sqrt(variance.sum()),
        "p_at_most": min(1.0, lower.sum()),
        "count_nll": -np.log(observed).mean(),
        "expected_groups": [
            pmf[:, 0].sum(),
            pmf[:, 1].sum(),
            pmf[:, 2:5].sum(),
            pmf[:, 5:10].sum(),
            len(mu) - pmf[:, :10].sum(),
        ],
    }


def count_models(plan, test, k):
    values = np.arange(int(test.counts.sum()) + 1)
    out = {}
    for name, law in plan.states.items():
        if name == "opening":
            continue
        w = law.weight[plan.split :]
        rates = law.rate[plan.split :]
        mean = (w * rates).sum(axis=1)
        var = mean + (w * (rates - mean[:, None]) ** 2).sum(axis=1)
        pmf = np.sum(poisson.pmf(values[None, :, None], rates[:, None, :]) * w[:, None, :], axis=2)
        out[name] = count_comparison(test, pmf, mean, var)
    train = plan.features[: plan.split]
    initial = np.zeros(train.shape[1] + 1)
    coef, info = optimize(lambda b: count_objective(b, train, k), initial)
    mean = np.exp(plan.features[plan.split :] @ coef[:-1])
    shape = np.exp(coef[-1])
    if abs(coef[-1]) >= 8:
        raise ValueError("Extreme fitted Gamma shape")
    pmf = nbinom.pmf(values[None, :], shape, (shape / (shape + mean))[:, None])
    out["gamma"] = count_comparison(test, pmf, mean, mean + mean**2 / shape)
    out["gamma"].update(shape=shape, gradient=info["max_gradient"])
    return out, 1 - pmf[:, 0]


def binary_alternatives(plan, training, test):
    split = plan.split
    menu = training.menu + test.menu
    y = training.y["file"]
    test_y = test.y["file"]
    forecasts = {"game": test.products["file"]["game"], "full": test.products["file"]["full"]}
    # The scale-only model has no categorical columns. Drop the sector
    # block as an explicit extrapolation stress on the wider controls.
    width = sum(len({m.code[:n] for m in training.menu}) for n in (2, 4))
    for name in ("scale", "activity", "full"):
        x = design(menu, split, name)
        if name != "scale":
            reduced = x[:, :-width]
            b, _ = binary_fit(reduced[:split], y)
            forecasts[name + "_no_sector"] = expit(reduced[split:] @ b)
        for frailty in (False, True):
            beta, _ = optimize(
                lambda b, x=x, frailty=frailty: cloglog(b, x[:split], y, frailty=frailty),
                np.zeros(x.shape[1]),
            )
            rate = np.exp(x[split:] @ beta)
            key = name + ("_mixed" if frailty else "_poisson")
            forecasts[key] = (
                (-np.expm1(-rate[:, None] * M[:3])) @ WEIGHT[:3] if frailty else -np.expm1(-rate)
            )
    counts, gamma = count_models(plan, test, training.counts)
    forecasts["gamma"] = gamma
    largest = max(
        sorted({m.code[:2] for m in test.menu}),
        key=lambda key: sum(m.code.startswith(key) for m in test.menu),
    )
    mask = np.array([m.code[:2] == largest for m in test.menu])
    losses = {
        name: [loss(test_y[use], p[use]).mean() for use in (mask, ~mask)]
        for name, p in forecasts.items()
    }
    return {
        "observed_names": int(test.counts.sum()),
        "groups": np.histogram(test.counts, [0, 1, 2, 5, 10, np.inf])[0].tolist(),
        "counts": counts,
        "alternatives": score(test_y, forecasts),
        "largest_then_rest": losses,
    }
