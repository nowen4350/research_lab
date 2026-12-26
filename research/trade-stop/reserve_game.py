"""Illustrative pay-as-bid procurement followed by a zero-sum regret comparison."""

from fractions import Fraction as F
from math import sumprod

# Whole menu levels. Ask units are twice the cost of holding one unit of stock.
BLOCK = 25000
ASKS = (5, 1, 8, 3)


def award(offers, quantity):
    """Least payment with divisible bids. A marginal price proves a lower bound."""
    if quantity < 0 or any(p < 0 or q <= 0 for p, q in offers):
        raise ValueError("Invalid offer or target")
    remaining = quantity
    cost = price = 0
    for p, q in sorted(offers):
        if remaining == 0:
            break
        price = p
        taken = min(q, remaining)
        remaining -= taken
        cost += p * taken
    bound = price * quantity - sum(max(0, price - p) * q for p, q in offers)
    if remaining or cost != bound:
        raise ValueError("Auction shortfall or invalid bound")
    return cost


def saddle(matrix, buyer, stress):
    if any(
        len(p) != n or sum(p) != 1 or min(p) < 0
        for p, n in ((buyer, len(matrix)), (stress, len(matrix[0])))
    ):
        raise ValueError("Invalid mixed strategy")
    upper = max(sumprod(buyer, col) for col in zip(*matrix, strict=True))
    lower = min(sumprod(stress, row) for row in matrix)
    if lower != upper:
        raise ValueError("Game has an open duality gap")
    return upper


def menu(results, quantities):
    from scipy.optimize import linprog

    offers = [(p, BLOCK) for p in ASKS]
    costs = [[F(award(offers, k), 2) + r["stock"][k] for r in results] for k in quantities]
    if any(c.denominator != 1 for row in costs for c in row):
        raise ValueError("Menu requires whole stock-equivalent costs")
    costs = [[int(c) for c in row] for row in costs]
    oracle = list(map(min, zip(*costs, strict=True)))
    matrix = [[c - o for c, o in zip(row, oracle, strict=True)] for row in costs]
    n = len(matrix)
    res = linprog(
        [0] * n + [1],
        A_ub=[[*col, -1] for col in zip(*matrix, strict=True)],
        b_ub=[0] * len(oracle),
        A_eq=[[1] * n + [0]],
        b_eq=[1],
        method="highs-ds",
    )
    if not res.success:
        raise ValueError(res.message)
    buyer, stress = (
        [F(float(v)).limit_denominator(10**6) for v in seq]
        for seq in (res.x[:-1], -res.ineqlin.marginals)
    )
    value = saddle(matrix, buyer, stress)
    return dict(
        quantities=quantities,
        asks_twice_cost=ASKS,
        costs=costs,
        regret=matrix,
        best_pure=min(map(max, matrix)),
        buyer=list(map(str, buyer)),
        stress=list(map(str, stress)),
        value=str(value),
    )


def game(results):
    blocks = [BLOCK * i for i in range(5)]
    basic = menu(results, blocks)
    partial = menu(results, sorted([*blocks, 52092]))
    # Fix the original whole-block comparison even when buyers may take
    # a partial offer. The two dual supports meet at this order size.
    if [min(col) for col in zip(*basic["costs"], strict=True)] != [283787, 302725, 352725]:
        raise ValueError("Changed reference")
    if [(r["intercept"], r["slope"]) for r in (results[0], results[2])] != [
        (390063, 3),
        (302725, 0),
    ]:
        raise ValueError("Changed supporting bounds")
    x = [F(k == 52092) for k in partial["quantities"]]
    y = [F(5, 6), F(0), F(1, 6)]
    if saddle(partial["regret"], x, y) != 5230:
        raise ValueError("Changed partial-award game")
    return {"whole": basic, "partial": partial}
