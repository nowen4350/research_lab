"""Exact maximin reallocation at fixed total pressure, using two payoff columns.

A plan is (saving under responsive rewards, saving under frozen rewards, bits).
Each product uses two bits: neither, remove pressure, or accelerate. The bits
are a private witness. All public outputs are aggregate.
"""

from collections import defaultdict
from fractions import Fraction
from itertools import product
from math import gcd

ZERO = (0, 0, 0)


def programs(costs, families):
    """Enumerate *within* each heading, minimizing over the one shared priority."""
    groups = defaultdict(list)
    for i, family in enumerate(families):
        groups[family].append(i)
    if not groups or len(families) != len(costs):
        raise ValueError("Missing family")
    # Binary floats have power-of-two denominators. Preserve every stored bit.
    scale = max(float(x).as_integer_ratio()[1] for row in costs for s in row for r in s for x in r)

    def units(x):
        n, d = float(x).as_integer_ratio()
        return n * (scale // d)

    gains = [
        [[[units(c[1]) - units(c[k]) for k in (1, 0, 2)] for c in state] for state in row]
        for row in costs
    ]
    blocks = []
    for members in groups.values():
        block = []
        for moves in product(range(3), repeat=len(members)):
            key = moves.count(2) - moves.count(1)
            bits = sum(k << (2 * i) for i, k in zip(members, moves, strict=True))
            worst = [
                min(
                    sum(gains[i][z][r][k] for i, k in zip(members, moves, strict=True))
                    for z in range(2)
                )
                for r in range(2)
            ]
            block.append((key, *worst, bits))
        blocks.append(block)
    return blocks, scale


def scalar(blocks, w, v):
    """Best weighted sum and upper bounds at each remaining pressure balance."""
    table = {0: ZERO}
    bounds = [{0: 0}]
    for block in reversed(blocks):
        best = {}
        for delta, a, b, bits in block:
            if delta not in best or w * a + v * b > best[delta][0]:
                best[delta] = (w * a + v * b, a, b, bits)
        value, step = {}, {}
        for d, (price, x, y, flags) in best.items():
            for k, (a, b, bits) in table.items():
                total = price + bounds[-1][k]
                if d + k not in value or total > value[d + k]:
                    value[d + k] = total
                    step[d + k] = (x + a, y + b, flags | bits)
        bounds.append(value)
        table = step
    return table[0], bounds[::-1]


def objective(plan):
    a, b, bits = plan
    return min(a, b), a + b, -bits.bit_count()


def maximize(program, charge):
    """Solve the pure (indivisible) schedule problem, even across duality gaps."""
    n, d = charge.numerator, charge.denominator
    blocks = [
        [
            (k, a * d - n * bits.bit_count(), b * d - n * bits.bit_count(), bits)
            for k, a, b, bits in row
        ]
        for row in program
    ]
    left, _ = scalar(blocks, 0, 1)
    right, _ = scalar(blocks, 1, 0)
    if left[0] >= left[1]:
        return left
    if right[1] >= right[0]:
        return right
    incumbent = max(ZERO, left, right, key=objective)
    # Intersect the two supporting lines. A maximizing point above their
    # intersection replaces one side. A flat face may bridge two integer plans.
    while True:
        w, v = left[1] - right[1], right[0] - left[0]
        factor = gcd(w, v)
        w, v = w // factor, v // factor
        candidate, bounds = scalar(blocks, w, v)
        incumbent = max(incumbent, candidate, key=objective)
        if bounds[0][0] <= (w + v) * min(incumbent[:2]):
            return incumbent
        if bounds[0][0] == w * left[0] + v * left[1]:
            break
        if candidate[0] < candidate[1]:
            left = candidate
        else:
            right = candidate

    # Retain all nondominated sums that can still beat the feasible incumbent.
    # The weighted optimum of a suffix is an upper bound, never a lottery.
    cutoff = (w + v) * min(incumbent[:2])
    live = {0: [ZERO]}
    for block, bound in zip(blocks, bounds[1:], strict=True):
        pending = defaultdict(list)
        for delta, x, y, flags in block:
            for k, prior in live.items():
                if -k - delta not in bound:
                    continue
                price = w * x + v * y + bound[-k - delta]
                for a, b, bits in prior:
                    if w * a + v * b + price > cutoff:
                        pending[k + delta].append((a + x, b + y, bits | flags))
        live = {}
        for key, plans in pending.items():
            frontier = []
            for point in sorted(plans, reverse=True):
                if not frontier or point[1] > frontier[-1][1]:
                    frontier.append(point)
            live[key] = frontier
    return max([incumbent, *live.get(0, [])], key=objective)


def verify_plan(costs, families, bits):
    """Independently rescore the witness using exact rationals."""
    totals = defaultdict(Fraction)
    changes = []
    for i, (row, family) in enumerate(zip(costs, families, strict=True)):
        action = (bits >> (2 * i)) & 3
        if action:
            changes.append(action)
            for z, r in product(range(2), repeat=2):
                c = row[z][r]
                totals[family, z, r] += Fraction(float(c[1])) - Fraction(
                    float(c[0 if action == 1 else 2])
                )
    if changes.count(1) != changes.count(2) or bits.bit_count() != len(changes):
        raise ValueError("Unbalanced package")
    return tuple(sum(min(totals[h, z, r] for z in (0, 1)) for h in set(families)) for r in (0, 1))


def package(costs, families, *, within=False):
    """Highest guaranteed total saving and sharp per-action error threshold."""
    blocks, scale = programs(costs, families)
    if within:
        blocks = [[p for p in choices if p[0] == 0] for choices in blocks]
    charge = Fraction(0)
    result = {
        "products": len(costs),
        "families": len(blocks),
        "local_profiles": sum(map(len, blocks)),
        "threshold_exchanges": 0,
    }
    # Subtract a common charge per edit. A positive optimum supplies a strictly
    # larger feasible savings/edit ratio. Finitely many plans imply termination.
    while True:
        x, y, bits = maximize(blocks, charge)
        savings = verify_plan(costs, families, bits)
        edits = bits.bit_count()
        net = min(savings) * scale - charge * edits
        if net != Fraction(min(x, y), charge.denominator) or net < 0:
            raise ValueError("Invalid worst-case witness")
        if not charge:
            result.update(maximum=float(min(savings)), exchanges=edits // 2)
        if not net:
            break
        charge = min(savings) * scale / edits
        result.update(threshold_exchanges=edits // 2)
    result["critical_error"] = float(charge / (2 * scale))
    return result
