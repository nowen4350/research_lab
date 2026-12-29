"""Independent checks for the inventory auction and its published timing trace."""

import argparse
import json
import statistics
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path

from clearing_bench import EXACT, GRID, STEPS, TRUTH

HERE = Path(__file__).parent
TRACE = HERE / "clearing-times.json"


def keep(stock, duration):
    if min(stock, duration) < 0:
        raise ValueError("Negative input")
    return F(stock) / (1 + stock * duration)


def timeline(steps):
    x = F()
    for quantity, duration in steps:
        if quantity < 0:
            raise ValueError("Negative delivery")
        x = keep(x + quantity, duration)
    return x


def prices(v, w):
    """Return an allocation and prices, or no equilibrium. 0 is the kit."""
    if v <= 0 or not w or min(w) < 0:
        raise ValueError("Expected positive kit and nonnegative repair bids")
    if sum(w) <= v:
        return 0, w
    for j, bid in enumerate(w):
        if bid >= v + max([0, *w[:j], *w[j + 1 :]]):
            return j + 1, tuple(v if i == j else 0 for i in range(len(w)))
    return None


def demands(v, w, p, allocation):
    """Check both payoff maximizations by listing deviations."""
    a = v - sum(p)
    b = [bid - price for bid, price in zip(w, p, strict=True)]
    return (
        min(p) >= 0
        and (a if allocation == 0 else 0) == max(0, a)
        and (0 if allocation == 0 else b[allocation - 1]) == max(0, *b)
        and (allocation == 0 or all(price == 0 for i, price in enumerate(p, 1) if allocation != i))
    )


def sat_check():
    from pysat.examples.rc2 import RC2
    from pysat.formula import WCNF

    checked = 0
    for n in (*range(1, 10), 32, 96):
        for seed in range(40):
            m, u = 1 + seed % 16, seed % 8 + 1
            w = [1 + (i * i + 3 * seed + i) % 11 for i in range(n)]
            v = keep(m, F(u, 256))
            weights = [v.numerator, *(x * v.denominator for x in w)]
            formula = WCNF()
            for i, j in combinations(range(1, n + 2), 2):
                formula.append([-i, -j])
            for i, bid in enumerate(weights, 1):
                formula.append([i], weight=bid)
            with RC2(formula, adapt=True) as engine:
                chosen = [x for x in engine.compute() if x > 0 and x <= n + 1]
                if (
                    len(chosen) != 1
                    or weights[chosen[0] - 1] != max(weights)
                    or sum(weights) - engine.cost != max(weights)
                    or (m * 256 >= max(w) * (256 + u * m)) != (weights[0] == max(weights))
                ):
                    raise ValueError((n, seed, chosen))
            checked += 1
    print(checked, "weighted partial MaxSAT comparisons")


def audit(trace):
    if (trace["triples"], trace["yes"], trace["ties"]) != (len(GRID), sum(TRUTH), 1):
        raise ValueError("Changed population")
    methods = {"lean", *map(str, STEPS)}
    if set(trace["samples"]) != methods or set(trace["summary"]) != methods:
        raise ValueError("Incomplete comparison")
    for k, r in trace["samples"].items():
        s = trace["summary"][k]
        if len(r["ns"]) != 9 or min(r["ns"]) <= 0 or r["warmup_ns"] < 10**7 or r["loops"] < 1:
            raise ValueError("Invalid timing data")
        scale = r["loops"] * len(GRID)
        if s["ns_per_query"] != [
            round(f(r["ns"]) / scale, 3) for f in (min, statistics.median, max)
        ]:
            raise ValueError("Wrong quantile")
        if k in {"lean", "-1"}:
            bits = [w * (256 + m * u) <= 256 * m for m, u, w in GRID]
            max_err = None
        else:
            steps = int(k)

            def endpoint(m, u, steps=steps):
                if steps == 0:
                    return m / (1 + m * u / 256)
                x = float(m)
                h = 1 / steps

                def g(z):
                    return -u / 256 * z * z

                for _ in range(steps):
                    a = g(x)
                    b = g(x + a * h / 2)
                    c = g(x + b * h / 2)
                    d = g(x + c * h)
                    x += h * (a + 2 * b + 2 * c + d) / 6
                return x

            points = {(m, u): endpoint(m, u) for m, u in product(range(1, 33), range(1, 9))}
            bits = [w <= points[m, u] for m, u, w in GRID]
            max_err = max(
                float(abs(F(points[m, u]) - x)) for (m, u, _), x in zip(GRID, EXACT, strict=True)
            )
        wrong = [i for i, b in enumerate(bits) if b != TRUTH[i]]
        if (s["yes"], s["wrong"], s["wrong_ties"], s["max_error"]) != (
            sum(bits),
            len(wrong),
            sum(EXACT[i] == GRID[i][2] for i in wrong),
            max_err,
        ):
            raise ValueError(f"Check {k} decisions and errors")
    print(len(GRID), "decisions per method,", 9 * len(methods), "timed batches checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path)
    parser.add_argument("--trace", type=Path, default=TRACE)
    args = parser.parse_args()
    audit(json.loads(args.trace.read_text()))
    if args.sources:
        import logging

        from data.evidence import anchors, archived, read

        logging.getLogger("pypdf").setLevel(logging.ERROR)
        receipt = (args.sources / "lean-timing.csv").read_text().splitlines()
        if [float(x.split(",")[2]) for x in receipt] != read(args.trace)["check_seconds"]:
            raise ValueError("Changed proof check times")

        docs = read(HERE / "clearing-readings.json")["documents"]
        if set(docs) != {"cert", "maxsat", "auction", "immler"}:
            raise ValueError("Source gap")
        for k, doc in docs.items():
            anchors(archived(args.sources, k, doc), doc)
        print(len(docs), "readings", sum(len(r["checks"]) for r in docs.values()), "passages")
        sat_check()
