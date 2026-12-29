"""Simultaneous three-seller objections. Numerical imports only at execution."""

from dataclasses import dataclass

from objection_history import panel

# value of agency swing, charge sign, called fraction, book index
GAMES = {
    "rich": (0, 0, 0, 0),
    "pivotal": (2, 0, 0, 0),
    "charge": (0, 1, 0.09, 0),
    "game": (2, 1, 0.09, 0),
    "full": (2, 1, 1, 0),
    "shares": (2, 1, 0.09, 1),
    "maximum": (2, 1, 0.09, 2),
    "reverse": (2, -1, 0.09, 0),
}
MODELS = ("rate", "scale", "frequency", "adaptive", *GAMES)
RIDGE = 3.0


def pivotal(p):
    """Probability neither of two rival sellers preempts a swing."""
    import numpy as np

    x = 1 - 0.5 * p
    return np.column_stack((x[:, 1] * x[:, 2], x[:, 0] * x[:, 2], x[:, 0] * x[:, 1]))


def equilibrium(index, gain):
    import numpy as np
    from scipy.special import expit

    if index.ndim != 2 or index.shape[1] != 3 or not 0 <= gain <= 2:
        raise ValueError("Expected three sellers and a contracting gain")
    p = expit(index)
    if not gain:
        return index, p, 0.0
    for _ in range(60):
        u = index + gain * (pivotal(p) - 1)
        q = expit(u)
        error = float(np.max(np.abs(q - p)))
        if error <= 1e-12:
            return u, q, float(np.max(np.abs(q - expit(index + gain * (pivotal(q) - 1)))))
        p = q
    raise ArithmeticError("Equilibrium did not converge")


def response_score(p, y, gain):
    """Implicit derivative of total log loss w.r.t. each cost-adjusted index.

    Solve (I - D H') g = p - y. D is diag(p(1-p)) and H differentiates
    the pivotal return w.r.t. all three probabilities. Vectorized elimination
    avoids constructing a batch of dense Jacobians for the optimizer.
    """
    import numpy as np

    if not gain:
        return p - y
    d0, d1, d2 = (gain / 2 * p * (1 - p)).T
    a, b, c = (1 - p / 2).T
    y0, y1, y2 = (p - y).T
    # rows (1, d0*c, d0*b), (d1*c, 1, d1*a), (d2*b, d2*a, 1)
    left = 1 - d1 * d0 * c * c
    right = 1 - d2 * d0 * b * b
    cross = a - d0 * b * c
    rhs1 = y1 - d1 * c * y0
    rhs2 = y2 - d2 * b * y0
    det = left * right - d1 * d2 * cross * cross
    g1 = (rhs1 * right - d1 * cross * rhs2) / det
    g2 = (rhs2 * left - d2 * cross * rhs1) / det
    g0 = y0 - d0 * (c * g1 + b * g2)
    return np.column_stack((g0, g1, g2))


def objective(theta, x, y, value, offset):
    import numpy as np

    u, p, _ = equilibrium((x @ theta).reshape(-1, 3) + offset, value)
    loss = np.sum(np.logaddexp(0, u) - y * u)
    grad = x.T @ response_score(p, y, value).ravel()
    penalty = RIDGE * theta[3:]
    grad[3:] += penalty
    return loss + 0.5 * (penalty @ theta[3:]), grad


def standardize(a, n):
    import numpy as np

    ref = a[:n]
    sd = np.std(ref, axis=0)
    z = (a - ref.mean(axis=0)) / np.where(sd < 1e-8, 1.0, sd)
    return np.clip(z, -6.0, 6.0)


@dataclass
class RiskSet:
    rows: list
    labels: object
    x: object
    frequency: object
    loads: object
    count: object
    short: int


def data(book, name):
    import numpy as np

    rows, y, xx, scores, loads, depth = [], [], [], [], [], []
    for row, label, features, rate, width, n, exposure in panel(book, name):
        if width != 11:
            raise ValueError("Unexpected scale specification")
        rows.append(row)
        if label is not None:
            if len(rows) - 1 != len(y):
                raise ValueError("Mixed training and test dates")
            y.append(label)
        xx.extend(features)
        scores.append(rate)
        loads.append(exposure)
        depth.append(n)
    x = np.asarray(xx, dtype=float)
    indicator = np.tile(np.eye(3), (len(rows), 1))
    # Product and request variables have separate slopes per seller.
    # History inputs are already specific to the seller at risk.
    base = standardize(x[:, :width], 3 * len(y))
    sectors = sorted({r.code[:4] for r in rows[: len(y)] if r.code})
    heads = np.asarray([[r.code[:4] == k for k in sectors] for r in rows], dtype=float)
    heads = np.repeat(heads, 3, axis=0)
    small = np.column_stack((base, heads))
    scale = np.column_stack([indicator] + [small * mask[:, None] for mask in indicator.T])
    rich = np.column_stack((scale, standardize(x[:, width:], 3 * len(y))))
    return RiskSet(
        rows,
        np.asarray(y, dtype=float),
        rich,
        np.asarray(scores),
        np.asarray(loads),
        np.asarray(depth),
        scale.shape[1],
    )


def design(risk, model):
    import numpy as np

    n = len(risk.labels)
    if model == "scale":
        return risk.x[:, : risk.short], 0, np.zeros_like(risk.loads[:, :, 0])
    if model == "adaptive":
        indicator = risk.x[:, :3]
        loads = standardize(np.log1p(0.09 * risk.loads.reshape(-1, 3)), 3 * n)
        extra = [loads * mask[:, None] for mask in indicator.T]
        return np.column_stack([risk.x] + extra), 0, np.zeros_like(risk.loads[:, :, 0])
    value, sign, take, idx = GAMES[model]
    return risk.x, value, -sign * np.log1p(take * risk.loads[:, :, idx])


def solve(risk, model, init=None):
    import numpy as np
    from scipy.optimize import minimize
    from scipy.special import logit

    y = risk.labels
    n = len(y)
    if np.any(y.sum(axis=0) == 0) or np.any(y.sum(axis=0) == n):
        raise ValueError("Seller has no training variation")
    rates = y.mean(axis=0)
    if model == "rate":
        return np.tile(rates, (len(risk.rows), 1)), rates, (0, 0.0, 0.0)
    if model == "frequency":
        return risk.frequency, np.empty(0), (0, 0.0, 0.0)
    x, gain, offsets = design(risk, model)
    start = np.zeros(x.shape[1])
    start[:3] = logit(rates)
    if init is not None:
        start[: len(init)] = init
    fit = minimize(
        objective,
        start,
        args=(np.ascontiguousarray(x[: 3 * n]), y, gain, offsets[:n]),
        method="L-BFGS-B",
        jac=True,
        options={"maxiter": 1000, "maxcor": 35, "gtol": 1e-6, "ftol": 1e-13},
    )
    grad = float(np.max(np.abs(fit.jac)))
    if not fit.success or grad > 0.005 or not np.isfinite(grad):
        raise ArithmeticError((model, fit.message, grad))
    _, p, res = equilibrium((x @ fit.x).reshape(-1, 3) + offsets, gain)
    if not np.isfinite(p).all() or res > 1e-12:
        raise ArithmeticError("Invalid equilibrium prediction")
    return p, fit.x, (int(fit.nit), grad, res)
