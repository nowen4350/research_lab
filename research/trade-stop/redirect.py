# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["scipy>=1.15,<2","numpy>=2.2,<3"]
# ///
"""Use HiGHS to search. Accept an answer only on exact primal/dual agreement."""

import argparse
import json
from collections import Counter
from pathlib import Path

from reserve_game import game

HERE = Path(__file__).parent
LEAN = HERE.parents[1] / "proofs/Studies/Redirect.lean"
CODES = ["841510" + s for s in ("3040", "3060", "3080", "6000", "9000")]
OPEN = list(range(0, 50, 10))
LAGS = range(3)


def calendar():
    table = json.loads((HERE / "tariff.json").read_bytes())["ten_month_classes_2026"]
    data = [table[k] for k in CODES]
    if sorted(table) != CODES or any(len(s) != 10 for s in data):
        raise ValueError("Changed tariff coverage")
    for s in data:
        for w, c in s:
            if type(w) is not int or type(c) is not int or not 0 <= c <= w:
                raise ValueError("Invalid world and Chinese item counts")
    return data


def rows(data, lag):
    """Each row is (spend, receive, due, supply, coefficient of shared pace)."""
    if lag not in range(9):
        raise ValueError("Invalid whole-month lag")
    for start, series in zip(OPEN, data, strict=True):
        for t, (w, c) in enumerate(series):
            i = start + t
            extra = (w - c) // 4 if t >= 2 else 0
            spend = [i + 1] if t < 9 else []
            receive = [i]
            if 2 <= t < 10 - lag:
                spend.append(i + 50)
                yield [i + 50], [], 0, extra, 0
            if t >= 2 + lag:
                receive.append(i + 100 - lag)
            yield spend, receive, c, extra, 0
    for t in range(2, 10 - lag):
        out = [j + 50 + t for j in OPEN]
        yield out, [], 0, 0, 1
        yield [j + 100 + t for j in OPEN], out, 0, 0, 0


def verify(matrix, k, x, weights):
    if (
        type(k) is not int
        or k < 0
        or len(x) != 150
        or any(type(v) is not int or v < 0 for v in x)
        or len(weights) != len(matrix)
        or any(type(y) is not int or y not in (0, 1) for y in weights)
    ):
        raise ValueError("Invalid integer certificate")
    slack = Counter(OPEN)
    intercept = slope = 0
    for (spend, receive, need, base, rate), y in zip(matrix, weights, strict=True):
        if need + sum(x[i] for i in spend) > base + rate * k + sum(x[i] for i in receive):
            raise ValueError("Infeasible primal plan")
        if y:
            slack.update(spend)
            slack.subtract(receive)
            intercept += need - base
            slope += rate
    if min(slack.values()) < 0:
        raise ValueError("Infeasible dual weights")
    objective = sum(x[i] for i in OPEN)
    if intercept - slope * k != objective:
        raise ValueError("Open duality gap")
    return objective, intercept, slope, sorted(slack.elements())


def solve(matrix, k):
    import numpy as np
    from scipy.optimize import linprog

    a = np.zeros((len(matrix), 150))
    b = np.zeros(len(matrix))
    c = np.zeros(150)
    c[OPEN] = 1
    for n, (spend, receive, need, base, rate) in enumerate(matrix):
        for i in spend:
            a[n, i] += 1
        for i in receive:
            a[n, i] -= 1
        b[n] = base + rate * k - need
    res = linprog(c, A_ub=a, b_ub=b, method="highs-ds")
    if not res.success:
        raise ValueError(res.message)
    x = [round(float(v)) for v in res.x]
    mask = [round(-float(v)) for v in res.ineqlin.marginals]
    objective, intercept, slope, pad = verify(matrix, k, x, mask)
    return objective, x, (mask, pad), intercept, slope


def explore(data, lag):
    matrix = list(rows(data, lag))
    cache = {}

    def at(k):
        if k not in cache:
            cache[k] = solve(matrix, k)
        return cache[k]

    high = max(sum((w - c) // 4 for w, c in month) for month in zip(*data, strict=True)) + 1
    floor, _, flat, _, slope = at(high)
    if slope or at(0)[0] <= floor:
        raise ValueError("Expected a nontrivial flexibility threshold and flat bound")
    lo, hi = 0, high
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if at(mid)[0] == floor:
            hi = mid
        else:
            lo = mid
    _, plan, _, _, _ = at(hi)
    _, _, strict, _, _ = at(lo)
    verify(matrix, hi, plan, flat[0])
    sample = {k: at(k)[0] for k in sorted({0, 10000, 25000, 50000, 52092, 75000, 100000, lo, hi})}
    print(
        f"Lag {lag}: {len(matrix)} rows, {len(cache)} solves, floor {floor}, "
        f"first pace {hi}, stocks {sample}"
    )
    intercept, slope = at(52092)[-2:]
    return {
        "lag": lag,
        "pace": hi,
        "floor": floor,
        "stock": sample,
        "intercept": intercept,
        "slope": slope,
    }, (plan, flat, strict)


def vector(values):
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError("Only natural-number literals may enter Lean")
    return (
        "[\n    "
        + ",\n    ".join(",".join(map(str, values[i : i + 24])) for i in range(0, len(values), 24))
        + "]"
    )


def projection(data, solutions):
    lines = ["def importsByClass : List (List (Nat × Nat)) := ["]
    lines.append(
        ",\n".join("  [" + ",".join(f"({w},{c})" for w, c in series) + "]" for series in data) + "]"
    )
    for result, (plan, flat, strict) in solutions:
        lag = result["lag"]
        lines.append(f"def allocation{lag} : List Nat := {vector(plan)}")
        for name, (mask, pad) in (("flat", flat), ("strict", strict)):
            lines.append(
                f"def {name}{lag} : Cut := ⟨({vector(mask)} : List Nat).map (· == 1), "
                f"{vector(pad)}⟩"
            )
    return "\n\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--posterior-bounds", action="store_true", help="check the joint supply LP")
    args = ap.parse_args()
    if args.posterior_bounds:
        from posterior_fast import verify as verify_posterior

        verify_posterior()
        return
    data = calendar()
    solutions = [explore(data, lag) for lag in LAGS]
    start = "-- BEGIN solver data\n"
    end = "-- END solver data\n"
    header, rest = LEAN.read_text().split(start)
    _, footer = rest.split(end)
    lean = header + start + projection(data, solutions) + end + footer
    results = json.dumps([r for r, _ in solutions], indent=2) + "\n"
    auction = json.dumps(game([r for r, _ in solutions]), indent=2) + "\n"
    for path, text in (
        (LEAN, lean),
        (HERE / "redirect.json", results),
        (HERE / "reserve_game.json", auction),
    ):
        if args.write:
            path.write_text(text)
        elif text != path.read_text():
            raise SystemExit(f"Recheck {path.name}: changed result or solver witness")


if __name__ == "__main__":
    main()
