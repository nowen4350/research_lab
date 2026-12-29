"""Sector-blocked estimation. The predictive API only receives training labels."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from tariff_game_model import GAMES, PRIORITY, continuation, log_probs


def standardize(raw, train):
    sample = raw[train]
    varies = np.ptp(sample, axis=0) > 1e-12
    x = raw[:, varies]
    if not x.shape[1]:
        return x
    return np.clip((x - x[train].mean(axis=0)) / x[train].std(axis=0), -5, 5)


def design(raw, train, quadratic=False):
    x = standardize(raw, train)
    if quadratic:
        a, b = np.triu_indices(x.shape[1])
        x = np.column_stack((x, standardize(x[:, a] * x[:, b], train)))
    return np.column_stack((np.ones(len(x)), x))


def likelihood(x, y, families, offset, shared, penalty):
    """Exact joint family log likelihood. Return objective and analytic gradient."""
    if len(y) == 0 or set(np.unique(y)) != {0, 1, 2}:
        raise ValueError("Need three training outcomes")
    _, family = np.unique(families, return_inverse=True)
    target = np.eye(3)[y]
    n = len(x)
    shift = PRIORITY[None, :, None] if shared else 0

    def objective(flat):
        beta = flat.reshape(-1, 2)
        logits = x @ beta + offset
        lp = log_probs(logits[:, None, :] + shift)
        obs = (lp * target[:, None, :]).sum(axis=-1)
        if shared:
            # The two columns are log joint probabilities for one entire family.
            totals = np.column_stack([np.bincount(family, weights=c) for c in obs.T])
            logsum = np.logaddexp(totals[:, 0], totals[:, 1])
            value = (np.log(2) - logsum).sum()
            weights = np.exp(totals - logsum[:, None])[family]
            expected = (weights[:, :, None] * np.exp(lp[:, :, 1:])).sum(axis=1)
        else:
            value = -obs.sum()
            expected = np.exp(lp[:, 0, 1:])
        grad = x.T @ (expected - target[:, 1:]) / n
        grad[1:] += penalty * beta[1:]
        regularizer = penalty * (beta[1:] ** 2).sum() / 2
        return value / n + regularizer, grad.ravel()

    return objective


def fit(x, y, families, offset, *, shared, quadratic=False):
    objective = likelihood(x, y, families, offset, shared, 0.002 if quadratic else 0.005)
    result = minimize(
        objective,
        np.zeros(2 * x.shape[1]),
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-14, "gtol": 1e-9, "maxiter": 2000},
    )
    norm = float(np.max(np.abs(result.jac)))
    if not result.success or not norm < 1e-6:
        raise ValueError("Fit did not converge", result.message, norm)
    return result.x.reshape(-1, 2), norm


@dataclass(frozen=True)
class Menu:
    chapter: np.ndarray
    family: np.ndarray
    industry: np.ndarray
    history: np.ndarray
    old: np.ndarray
    x: np.ndarray
    schedule: np.ndarray
    vulnerability: np.ndarray
    prior: np.ndarray
    pressure: np.ndarray
    first: np.ndarray


def menu(rows):
    if not rows or len({r["hs"] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicate products")
    chapter = np.array([int(r["hs"][:2]) for r in rows])
    families = np.array([r["hs"][:4] for r in rows])
    industry = np.array([r["industry"] for r in rows])
    history = np.array([r["history"] for r in rows])
    old = np.column_stack((history, [r["x"][:14] for r in rows]))
    v = np.array([r["v"] for r in rows])
    p = np.array([r["p"] for r in rows])
    x = np.column_stack((old, [r["change"] for r in rows], v, p))
    proposal, early, late = np.array([r["us"] for r in rows], dtype=bool).T
    if ((early | late) & ~proposal).any():
        raise ValueError("Revised code outside May proposal")
    pressure = np.select([early & late, early, late], [0.75, 1.0, 0.5])
    indicators = (proposal & ~early & ~late, early & ~late, late & ~early, early & late)
    schedule = np.column_stack((x, *indicators))
    return Menu(
        chapter,
        families,
        industry,
        history,
        old,
        x,
        schedule,
        v,
        p,
        pressure,
        np.array([r["first"] for r in rows], dtype=bool),
    )


def splits(data, scheme):
    if scheme == "refit":
        all_rows = np.arange(len(data.x))
        yield all_rows, all_rows
        return
    if scheme not in ("sector", "industry"):
        raise ValueError("Unknown split")
    for fold in range(5):
        test = data.chapter % 5 == fold
        train = ~test
        if scheme == "industry":
            train &= ~np.isin(data.industry, data.industry[test])
        if not test.any() or not train.any():
            raise ValueError("Empty fold")
        yield np.flatnonzero(train), np.flatnonzero(test)


INDEPENDENT = ("constant", "history", "old", "changes")


def predict_fold(data, train, test, training_labels):
    """Yield the two fitted indices before priority and strategic offsets."""
    common = design(data.x, train)
    schedule = design(data.schedule, train)
    const = common[:, :1]
    for name, x in (
        ("constant", const),
        ("history", design(data.history, train)),
        ("old", design(data.old, train)),
        ("changes", common),
        ("family", common),
        ("schedule", schedule),
        ("quadratic", design(data.schedule, train, quadratic=True)),
        *((name, common) for name in GAMES),
        ("game_schedule", schedule),
    ):
        shared = name not in INDEPENDENT
        game = GAMES.get("game" if name == "game_schedule" else name)
        offset = 0
        if game:
            terms = continuation(game, data.vulnerability[train], data.pressure[train])
            offset = terms.offset(data.prior[train])
        beta, norm = fit(
            x[train],
            training_labels,
            data.family[train],
            offset,
            shared=shared,
            quadratic=name == "quadratic",
        )
        yield name, x[test] @ beta, norm
