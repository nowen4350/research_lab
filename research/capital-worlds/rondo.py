"""Score a dated scheduling decision from the reported seed summaries."""

import argparse
import hashlib
import json
from fractions import Fraction as Q
from itertools import product
from operator import ge, le
from pathlib import Path

from rondo_source import LOADS, METHODS, RATES, extract

from data.evidence import read

HERE = Path(__file__).resolve().parent
DATA = HERE / "rondo-margins.json"
SUMMARY = HERE / "rondo.json"
LOCK = HERE / "rondo-lock.json"
PLAN = HERE / "rondo-plan.md"


def validate(lock):
    predictions = lock["predictions"]
    digest = hashlib.sha256(json.dumps(predictions, separators=(",", ":")).encode())
    if lock["prediction_sha256"] != digest.hexdigest():
        raise ValueError("Predictions changed")
    if hashlib.sha256(PLAN.read_bytes()).hexdigest() != lock["protocol_sha256"]:
        raise ValueError("Protocol changed")


def views(data):
    options = {s: {} for s in ("primary", "seed_means", "episodes", "goal_only")}
    for row in data["cells"]:
        n, h, m, g, c, time, a, b, pool_lo, u, p, x, y = row
        if not (
            0 <= pool_lo <= a <= b <= u <= 1000
            and 0 <= x <= y <= p
            and p > 0
            and 0 <= min(g, c) <= max(g, c) <= 500
            and time > 0
        ):
            raise ValueError("Bad endpoints")
        k = n, h, m
        options["primary"][k] = (Q(a, 1000), Q(b, 1000))
        options["seed_means"][k] = (Q(pool_lo, 1000), Q(u, 1000))
        options["episodes"][k] = (Q(x, p), Q(y, p))
        options["goal_only"][k] = (Q(g, 500),) * 2
    if len(data["cells"]) != 96 or set(options["primary"]) != set(product(LOADS, RATES, METHODS)):
        raise ValueError("Check workload coverage")
    if sum(op[0] > op[1] for table in options.values() for op in table.values()):
        raise ValueError("Reversed interval")
    return options


def decision(table, threshold=Q(3, 5)):
    if not 0 < threshold <= 1:
        raise ValueError("Invalid service floor")

    def credit(h, m, i=0):
        return max((n for n in LOADS if table[n, h, m][i] >= threshold), default=0)

    def lead(n, h, other):
        return table[n, h, "rondo"][0] - max(table[n, h, m][1] for m in other)

    def wave(h, i):
        return max(LOADS, key=lambda n: n * table[n, h, "rondo"][i])

    def doubles(h):
        prev = credit(h, "round-5")
        return prev > 0 and credit(h, "rondo") >= 2 * prev

    counts = {
        "guaranteed_vs_5_at_16": sum(lead(16, h, ["round-5"]) > 0 for h in RATES),
        "five_at_16": sum(table[16, h, "round-5"][0] >= threshold for h in RATES),
        "ahead_fixed_at_24": sum(lead(24, h, METHODS[2:5]) > 0 for h in RATES),
        "doubles_five": sum(map(doubles, RATES)),
        "wave_below_48": sum(wave(h, 0) < 48 for h in RATES),
    }
    return {
        "calls": counts,
        "robust": [[credit(h, m) for h in RATES] for m in METHODS],
        "possible": [[credit(h, m, 1) for h in RATES] for m in METHODS],
        "lower_wave": [wave(h, 0) for h in RATES],
        "upper_wave": [wave(h, 1) for h in RATES],
    }


def score(data, lock):
    validate(lock)
    options = views(data)
    primary = options["primary"]
    results = {mode: decision(table) for mode, table in options.items()}
    received = results["primary"]["calls"]
    pred = lock["predictions"]
    if [n for n, _, _ in pred] != list(received):
        raise ValueError("Prediction and test populations differ")
    verdict = [int({"<=": le, ">=": ge}[op](received[n], k)) for n, op, k in pred]
    cutoffs = {str(x): decision(primary, Q(x, 100))["robust"] for x in (50, 70)}
    figure = data["figure"]
    total = sum(x[10] for x in data["cells"])
    changed = sum(x[6:8] != x[8:10] for x in data["cells"])

    def pairs(n, name):
        return [int(z * 1000) for h in RATES for z in primary[n, h, name]]

    def blocks(name, i):
        return [int(n * 1000 * primary[n, h, name][i]) for h in RATES for n in LOADS]

    def choose(hz, index, modes):
        return max((int(n * 1000 * primary[n, hz, m][index]), -n, m) for m in modes for n in LOADS)

    triples = []
    for h in RATES:
        lower, n, _ = choose(h, 0, ["rondo"])
        old, k, mode = choose(h, 0, METHODS[2:5])
        ceiling, v, other = choose(h, 1, METHODS[2:5])
        triples.append([h, -n, lower, mode, -k, old, other, -v, ceiling])

    def examples():
        # Compare the same load under alternative weighting and denominators.
        return [
            a
            for n, h, m, *_rest, p, x, y in data["cells"]
            if n == 24 and h == "4.5" and m in ("rondo", "round-5")
            for a in [p, x, y]
        ]

    return {
        "rates_Hz": list(RATES),
        "policies": list(METHODS),
        "outcome": results,
        "sensitivity": cutoffs,
        "best_columns": [
            "Hz",
            "R load",
            "R worst",
            "fixed",
            "fixed load",
            "fixed worst",
            "optimistic fixed",
            "optimistic load",
            "optimistic score",
        ],
        "best_per_thousand": triples,
        "passed": sum(verdict),
        "certificates": {
            "sizes": [
                len(data["cells"]),
                len(data["cells"]) * 5,
                total,
                changed,
                figure["checked"],
                len(figure["flags"]),
                figure["rounded_matches"],
            ],
            "first": pairs(16, "rondo") + pairs(16, "round-5"),
            "second": pairs(24, "rondo")
            + [int(1000 * max(primary[24, h, m][1] for m in METHODS[2:5])) for h in RATES],
            "main": blocks("rondo", 0),
            "fixed": blocks("round-5", 0),
            "wave_best": blocks("rondo", 1),
            "goal": [
                int(n * 1000 * options["goal_only"][n, h, "rondo"][0]) for h in RATES for n in LOADS
            ],
            "premium": [value for row in triples for value in [row[2], row[5], row[8]]],
            "weighted": examples(),
            "verdict": [*received.values(), *verdict],
            "thresholds": [v for x in ("50", "70") for i in (3, 5) for v in cutoffs[x][i]],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--root", type=Path)
    args = parser.parse_args()
    lock = read(LOCK)
    data = read(DATA)
    if args.root:
        raw = args.root / "power-paths" / "work" / "rondo.pdf"
        if extract(raw, lock) != data:
            raise ValueError("Check source extraction and integer bounds")
    result = score(data, lock)
    if result != read(SUMMARY):
        raise ValueError("Recheck service decisions")
    cells, seeds, episodes, *_ = result["certificates"]["sizes"]
    print(
        f"Checked {cells} settings, {seeds} seed rows and {episodes} episodes. "
        f"{result['passed']}/5 frozen calls met."
    )


if __name__ == "__main__":
    main()
