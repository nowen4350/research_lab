"""Independent numerical check of the all-integer package search by SciPy/HiGHS."""

import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def verify(cost, families, result, *, within=False):
    """Binary remove/accelerate decisions, one lower bound per family and rule.

    Each family bound must hold in both priorities. A final variable is at
    most the sum of bounds under either rule. Scale small savings for HiGHS.
    """
    n = len(cost)
    groups, key = np.unique(families, return_inverse=True)
    h = len(groups)
    size = 2 * n + 2 * h + 1
    scale = 1e6
    integer = np.arange(size) < 2 * n
    bounds = Bounds(np.where(integer, 0.0, -np.inf), np.where(integer, 1.0, np.inf))
    menu = np.zeros((n, size))
    menu[:, :n] = menu[:, n : 2 * n] = np.eye(n)
    balance = np.zeros((h, size))
    balance[key, np.arange(n)] = 1
    balance[key, n + np.arange(n)] = -1
    constraints = [
        LinearConstraint(menu, -np.inf, 1),
        LinearConstraint(balance if within else balance.sum(axis=0), 0, 0),
    ]
    for r in (0, 1):
        block = slice(2 * n + h * r, 2 * n + h * (r + 1))
        for z in (0, 1):
            matrix = np.zeros((h, size))
            for j, k in enumerate((0, 2)):
                matrix[key, n * j + np.arange(n)] = (cost[:, z, r, k] - cost[:, z, r, 1]) * scale
            matrix[:, block] = np.eye(h)
            constraints.append(LinearConstraint(matrix, -np.inf, 0))
        total = np.zeros(size)
        total[block] = -1
        total[-1] = 1
        constraints.append(LinearConstraint(total, -np.inf, 0))

    objective = np.zeros(size)
    objective[-1] = -1
    errors = sorted({0.0, result["critical_error"], max(0.001, result["critical_error"])})
    for error in errors:
        objective[: 2 * n] = 2 * error * scale
        with warnings.catch_warnings():
            # SciPy passes this HiGHS option through with a warning.
            warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads")
            solution = milp(
                objective,
                integrality=integer,
                bounds=bounds,
                constraints=constraints,
                options={"mip_rel_gap": 0.0, "threads": 1},
            )
        expected = result["maximum"] if not error else 0.0
        if not solution.success or abs(-solution.fun / scale - expected) > 1e-9:
            raise ValueError("Mixed-integer verification failed")
    return len(errors)
