"""Reference schedules and solver formulations for overlapping sealed bids."""

from itertools import product
from random import Random

SIZES = (8, 32, 128)
METHODS = ("lean", "c", "python", "rc2", "lp", "labels")


def workloads():
    rng = Random(29122026)
    return {
        n: [
            [10] * n,
            [10] * (n - 1) + [2],
            [10] * (n - 1) + [8],
            [5, 10] * (n // 2),
            *[[rng.randint(1, 10) for _ in range(n)] for _ in range(4)],
        ]
        for n in SIZES
    }


def exhaustive():
    return [list(b) for n in range(7) for b in product(range(4), repeat=n)]


def enumerate_book(bids, extra=()):
    """All legal subsets, all maximizers, best welfare with each bid removed."""
    n = len(bids)
    choices = {}
    for mask in range(1 << n):
        if mask & (mask << 1) or any(mask & (1 << i) and mask & (1 << j) for i, j in extra):
            continue
        choices[mask] = sum(b for i, b in enumerate(bids) if mask & (1 << i))
    top = max(choices.values())
    return (
        len(choices),
        [k for k, v in choices.items() if v == top],
        top,
        [max(v for k, v in choices.items() if not k & (1 << i)) for i in range(n)],
    )


def optimum(bids, excluded=-1):
    # One global optimization per exclusion, independent of the price formula.
    old, best = 0, 0
    for i, b in enumerate(bids):
        old, best = best, best if i == excluded else max(best, old + b)
    return best


def verify(bids, result, brute=False):
    """Zero marks a loser. A winner stores 1 + invoice, including free winners."""
    if len(bids) != len(result) or any(type(y) is not int or y < 0 for y in result):
        raise ValueError("Invalid invoice array")
    if any(a and b for a, b in zip(result, result[1:], strict=False)):
        raise ValueError("Double booking")
    if brute:
        _, _, total, without = enumerate_book(bids)
    else:
        total = optimum(bids)
        without = [optimum(bids, j) for j in range(len(bids))]
    if sum(b for b, x in zip(bids, result, strict=True) if x) != total:
        raise ValueError("Suboptimal allocation")
    for i, (b, x) in enumerate(zip(bids, result, strict=True)):
        if x > b + 1 or (b - x + 1 if x else 0) != total - without[i]:
            raise ValueError(f"Wrong surplus at {i}")
    return total


def direct(bids):
    right = [0] * len(bids)
    r = 0
    for i in reversed(range(len(bids))):
        right[i] = r
        r = max(bids[i] - r, 0)
    out = []
    left, busy = 0, False
    for b, r in zip(bids, right, strict=True):
        busy = not busy and b > r
        out.append(1 + left + r if busy else 0)
        left = max(b - left, 0)
    return out


def pivotal(bids, solve):
    """Reuse the full optimum for losers. Only a winner needs another call."""
    total, wins = solve(None)
    return [
        1 + b + solve(i)[0] - total if win else 0
        for i, (b, win) in enumerate(zip(bids, wins, strict=True))
    ]


def maxsat(n):
    from pysat.examples.rc2 import RC2
    from pysat.formula import WCNF

    conflicts = [[-i, -(i + 1)] for i in range(1, n)]

    def run(bids):
        def solve(drop):
            formula = WCNF()
            for pair in conflicts:
                formula.append(pair)
            for i, b in enumerate(bids):
                if b and i != drop:
                    formula.append([i + 1], weight=b)
                else:
                    formula.append([-(i + 1)])
            with RC2(formula, adapt=True) as solver:
                model = solver.compute()
                if model is None:
                    raise ValueError("Infeasible MaxSAT")
                wins = [x > 0 for x in model[:n]]
                total = sum(b for b, w in zip(bids, wins, strict=True) if w)
                if total != sum(bids) - (bids[drop] if drop is not None else 0) - solver.cost:
                    raise ValueError("MaxSAT model disagrees with cost")
                return total, wins

        return pivotal(bids, solve)

    return run


def rounded(x):
    k = round(x)
    if abs(x - k) > 1e-7:
        raise ValueError(f"Nonintegral LP output {x}")
    return k


def linear(n, labels=False, *, solver=None):
    """Warm continuous simplex. Reuse structure and solver basis across books."""
    import highspy as hi
    import numpy as np

    h = hi.Highs() if solver is None else solver

    def ok(status):
        if status != hi.HighsStatus.kOk:
            raise ValueError(status)

    for tag, val in [
        ("output_flag", False),
        ("threads", 1),
        ("solver", "simplex"),
        ("presolve", "off"),
    ]:
        ok(h.setOptionValue(tag, val))

    def solve():
        ok(h.run())
        if h.getModelStatus() != hi.HighsModelStatus.kOptimal:
            raise ValueError("LP not optimal")

    if not labels:
        ok(h.addVars(n, np.zeros(n), np.ones(n)))
        h.setMaximize()
        ids = np.arange(n, dtype=np.int32)
        for i in range(n - 1):
            ok(h.addRow(-hi.kHighsInf, 1, 2, [i, i + 1], [1.0, 1.0]))

        def direct_lp(bids):
            ok(h.changeColsCost(n, ids, np.array(bids, dtype=float)))

            def without(i):
                if i is not None:
                    ok(h.changeColBounds(i, 0, 0))
                solve()
                total = rounded(h.getObjectiveValue())
                if i is None:
                    return total, [rounded(x) for x in h.getSolution().col_value]
                ok(h.changeColBounds(i, 0, 1))
                return total, None

            return pivotal(bids, without)

        return direct_lp

    # Minimize the sum of two chains of lower bounds. Each variable must
    # dominate both skipping and taking the last bid in its subpath.
    ok(h.addVars(2 * n, np.zeros(2 * n), np.full(2 * n, hi.kHighsInf)))
    ids = np.arange(2 * n, dtype=np.int32)
    ok(h.changeColsCost(2 * n, ids, np.ones(2 * n)))
    for j in range(2 * n):
        if j % n >= 2:
            ok(h.addRow(0, hi.kHighsInf, 2, [j, j - 2], [1.0, -1.0]))
        else:
            ok(h.addRow(0, hi.kHighsInf, 1, [j], [1.0]))
    for j in range(2 * n):
        if j % n:
            ok(h.addRow(0, hi.kHighsInf, 2, [j, j - 1], [1.0, -1.0]))
    ub = np.full(2 * n, hi.kHighsInf)

    def labels_lp(bids):
        ok(h.changeRowsBounds(2 * n, ids, np.array(bids + bids[::-1], dtype=float), ub))
        solve()
        vals = [rounded(x) for x in h.getSolution().col_value]
        pre = [0] + vals[:n]
        post = [0] + vals[n:]
        out, busy = [], False
        for i, b in enumerate(bids):
            j = n - 1 - i
            busy = not busy and post[j + 1] > post[j]
            out.append(1 + b + pre[i] + post[j] - pre[n] if busy else 0)
        return out

    return labels_lp
