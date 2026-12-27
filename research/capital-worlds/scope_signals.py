"""Three beliefs about cheaper software. Compare the separate fourth experiment."""

import argparse
import json
from decimal import Decimal
from fractions import Fraction as Q
from pathlib import Path

from pypdf import PdfReader

from data.evidence import normalized, read

HERE = Path(__file__).resolve().parent
OUT = HERE / "scope-signals.json"
LABELS = ["price", "fixed", "bias", "joint"]
# Jiang and Rubinton, Census working paper Table 5, top rows.
# Columns use tenths of percentage points. Negative signs are changes.
TABLE = [[9, 18, 19, 22, -6], [9, 15, -10, -16, 0], [9, 3, 13, 23, -3], [24, 23, 39, 49, -9]]


def extract(file):
    page = normalized(PdfReader(file).pages[35].extract_text())
    if "table 5: alternative software shocks" not in page:
        raise ValueError("Table moved")
    rows = []
    for key in (
        "sw inv share",
        "share adopting",
        "owned by top 1% frms",
        "sales share by top 1% frms",
        "aggregate labor share",
    ):
        v = page.split(key, 1)[1].split()[:4]
        if len(v) != 4 or not all(abs(Decimal(a) * 10) == int(abs(Decimal(a) * 10)) for a in v):
            raise ValueError("Table precision changed")
        rows.append([int(10 * Decimal(a)) for a in v])
    return [list(values) for values in zip(*rows, strict=True)]


def mixture(tab, weights):
    if min(weights) < 0 or sum(weights) != 1:
        raise ValueError("Require a probability vector")
    return [
        sum(x * y for x, y in zip(weights, column, strict=True))
        for column in zip(*tab[:3], strict=True)
    ]


def posterior(a, loss):
    """Implicit weights given expected adoption and expected labor-share decline."""
    p = Q(a + 4 * loss - 15, 27)
    b = Q(loss, 3) - 2 * p
    f = 1 - p - b
    return [p, f, b] if min(p, f, b) >= 0 else None


def bounds(a):
    if a < 3 or a > 18:
        raise ValueError("Expected adoption is outside this simplex")
    return [max(Q(131 - 13 * a, 4), Q(38 * a - 618, 3)), Q(348 - a, 15)]


def results(tab):
    cert = {}
    for label, (i, a, e, y, w) in zip(LABELS, tab, strict=True):
        cert[label] = [i, a, max(e, 0), max(-e, 0), max(y, 0), max(-y, 0), -w]
    gap = [x[-1] - sum(x[:3]) for x in zip(*tab, strict=True)]
    rows = []
    for i in range(101):
        prob = Q(i, 100)
        weights = [4 * prob / 5, 1 - prob, prob / 5]
        inv, a, e, y, w = mixture(tab, weights)
        if (
            inv != 9
            or a != 15
            or y != (-80 + 191 * prob) / 5
            or -5 * w != 27 * prob
            or posterior(a, -w) != weights
            or 27 * y != 168 - 40 * a - 191 * w
        ):
            raise ValueError("Belief vector changed")
        rows.append([i, *[str(v / 10) for v in (inv, a, e, y, w)]])
    lo, hi = bounds(15)
    rounding = [Q(27 + 40 + 191, 540), Q(27 + 80 + 382, 540)]
    cert["spread"] = [15, int(-lo), int(10 * hi), 10, 54, 10]
    cert["error"] = [n for v in rounding for n in (v.numerator, v.denominator)]
    return {
        "order": LABELS,
        "unit": "tenths of a percentage point",
        "columns": [
            "software investment share",
            "adoption",
            "top establishments",
            "top sales",
            "labor share",
        ],
        "table": tab,
        "jointMinusSum": gap,
        "curves": [[i, *map(str, bounds(i))] for i in range(3, 19)],
        "at15_unit": "probability percent followed by five expectations in percentage points",
        "at15": rows,
        "certificates": cert,
    }


def run():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    a = p.parse_args()
    if a.root and extract(a.root / "open-capital/work/scope.pdf") != TABLE:
        raise ValueError("Reconcile Table 5")
    d = results(TABLE)
    if a.build:
        OUT.write_text(json.dumps(d, indent=2) + "\n")
    elif d != read(OUT):
        raise ValueError("Check forecast geometry")
    print("20 model cells, 101 priors, 16 signal ranges and four counterfactuals")


if __name__ == "__main__":
    run()
