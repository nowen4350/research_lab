"""Reproduce the constructed matrix, rational trajectory bounds and counterexamples."""

import argparse
import json
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "stock-fit.json"
TARGET = F(761, 1000)
CENTERS = (F(1), F(98, 100), F(102, 100))
ROWS = ((1, 0, 1, 0), (1, 0, 0, 1), (0, 1, 1, 0))
X = tuple(r for r in ROWS for _ in range(2))
Y = tuple(y + d for y in CENTERS for d in (-F(1, 100), F(1, 100)))
MIN_LOSS = F(3, 5000)


def fitted(v):
    return [sum(a * b for a, b in zip(row, v, strict=True)) for row in X]


def loss(v):
    return sum((a - b) ** 2 for a, b in zip(fitted(v), Y, strict=True))


def witness(d, shift=F(0)):
    return (shift, F(2, 100) + 2 * d / 3 + shift, 1 - d / 3 - shift, F(98, 100) + d / 3 - shift)


def convergent(c, t, n):
    """Build the continued fraction from the bottom, independently of Lean's polynomials."""
    if not isinstance(n, int) or n < 1 or c <= 0 or t < 0:
        raise ValueError("Expected a positive order and rate and nonnegative time")
    den = F(2 * n - 1)
    for k in range(n - 1, 0, -1):
        den = 2 * k - 1 + c * t * t / den
    return c * t / den


def constant(c):
    """High-precision check only. The inequalities use rational endpoints."""
    with localcontext() as ctx:
        ctx.prec = 46
        s = (Decimal(c.numerator) / c.denominator).sqrt()
        a = (2 * s).exp()
        return s * (a - 1) / (a + 1)


def integrate(c, n, method):
    """Compare two time stepping schemes at the same number of steps."""
    x = 0.0
    h = 1 / n

    def rhs(y):
        return float(c) - y * y

    for _ in range(n):
        a = rhs(x)
        if method == "euler":
            x += h * a
        elif method == "rk4":
            b = rhs(x + h * a / 2)
            d = rhs(x + h * b / 2)
            e = rhs(x + h * d)
            x += h * (a + 2 * b + 2 * d + e) / 6
        else:
            raise ValueError(method)
    return x


def rate_cut(scale=10**8):
    """Bracket the threshold using certified tests on both sides of the gap."""
    if scale < 2:
        raise ValueError("Grid needs positive interior rates")

    def search(order):
        lo, hi = 0, scale
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if convergent(F(mid, scale), 1, order) >= TARGET:
                hi = mid
            else:
                lo = mid
        return lo, hi

    lo = F(search(5)[0], scale)
    hi = F(search(6)[1], scale)
    if not (0 < lo < hi and convergent(lo, 1, 5) < TARGET <= convergent(hi, 1, 6)):
        raise ValueError("The certificates do not separate the chosen rates")
    return {"fails": lo, "clears": hi}


def pair(x):
    return [x.numerator, x.denominator]


def scenario(delta):
    c = 1 + delta
    v = witness(delta)
    vals = {str(n): convergent(c, 1, n) for n in (3, 4, 5, 6)}
    if v[1] + v[3] != c or loss(v) != MIN_LOSS + F(2, 3) * delta**2:
        raise ArithmeticError("Calibration witness failed")
    if not (vals["4"] < vals["6"] < F(constant(c)) < vals["5"] < vals["3"]):
        raise ArithmeticError("Unexpected ordering")
    return {
        "rate": pair(c),
        "excess": pair(loss(v) - MIN_LOSS),
        "stock": {n: pair(y) for n, y in vals.items()},
        "decimal_check": str(constant(c)),
        "margin_lower": pair(vals["6"] - TARGET),
        "margin_upper": pair(vals["5"] - TARGET),
        "steps": {
            str(n): {m: f"{integrate(c, n, m):.10f}" for m in ("euler", "rk4")}
            for n in (4, 8, 16, 32, 64, 256)
        },
    }


def build():
    return {
        "matrix": X,
        "observations": [pair(v) for v in Y],
        "minimum": pair(MIN_LOSS),
        "target": pair(TARGET),
        "threshold": {k: pair(v) for k, v in rate_cut().items()},
        "cases": {
            k: scenario(v)
            for k, v in {
                "center": F(0),
                "low": -F(1, 1000),
                "high": F(1, 1000),
                "miss": -F(101, 100000),
            }.items()
        },
    }


def check_numpy():
    import numpy as np

    y = np.array(Y, dtype=float)
    coeff, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)
    if rank != 3 or not np.allclose(
        np.array(X) @ coeff, np.repeat(np.array(CENTERS, dtype=float), 2), rtol=0, atol=1e-12
    ):
        raise ValueError("Unexpected least-squares projection")
    best = sum((np.array(X) @ coeff - y) ** 2)
    if abs(best - float(MIN_LOSS)) > 1e-12 or abs(coeff[1] + coeff[3] - 1) > 1e-12:
        raise ValueError("Unexpected loss or missing cell")
    print(f"NumPy rank {rank}, loss {best:.8f}, target {coeff[1] + coeff[3]:.10f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--numpy", action="store_true")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        from data.evidence import anchors, archived, read

        docs = read(HERE / "stock-readings.json")["documents"]
        if set(docs) != {
            "cf",
            "barrier",
            "degrave",
            "immler",
            "davies",
            "estimability",
            "jochw",
            "quake",
        }:
            raise ValueError("Check the literature roster")
        for k, doc in docs.items():
            anchors(archived(args.evidence, k, doc), doc)
        print(len(docs), "documents and", sum(len(v["checks"]) for v in docs.values()), "passages")
    if args.numpy:
        check_numpy()
    body = json.dumps(build(), indent=2) + "\n"
    if args.save:
        RESULTS.write_text(body)
    elif RESULTS.read_text() != body:
        raise ValueError("Recompute stock-fit.json")
    print("Four rates, four orders, two endpoint tests and 48 time-step results matched.")


if __name__ == "__main__":
    main()
