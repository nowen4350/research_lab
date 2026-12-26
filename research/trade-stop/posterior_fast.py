"""Cross-check the compiled Lean counts, finite weights and transport bounds."""

import argparse
import hashlib
import json
import subprocess
import sys
from fractions import Fraction as F
from itertools import product
from statistics import median
from time import perf_counter

from posterior import HERE, OUT, SEED, N, distributions, draws, exact, feasible

PROOFS = HERE.parents[1] / "proofs"
BIN = PROOFS / ".lake/build/bin"
FAST = BIN / "posterior"
STREAM = BIN / "posterior-stream"


def counts(output, names, *, ratio=False):
    result = {}
    for key, line in zip(names, output.decode().splitlines(), strict=True):
        name, good, bad, *tail = line.split()
        good, bad = int(good), int(bad)
        if name != key or min(good, bad) < 0 or good + bad == 0:
            raise ValueError(f"Invalid result for {key}")
        if len(tail) != int(ratio) or (
            ratio and abs(F(tail[0]) - F(good, good + bad)) > F(1, 10**6)
        ):
            raise ValueError(f"Invalid probability for {key}")
        result[key] = good, bad
    return result


def certify(table, weights, max_loss):
    """Any feasible real joint table obeys the same row/column cover."""
    support = [i for i, w in enumerate(weights) if w]
    if set(table) != set(product(support, repeat=2)):
        raise ValueError("Wrong support")
    if any(type(z) is not int or z < 0 for z in table.values()):
        raise ValueError("Invalid mass")
    for i in support:
        row = sum(table[i, j] for j in support)
        column = sum(table[j, i] for j in support)
        if row != weights[i] or column != weights[i]:
            raise ValueError("Marginals changed")
    failures = [(i, j) for i, j in table if not feasible(i, j)]
    if any(i >= 5 and j >= 6 for i, j in failures):
        raise ValueError("Failure beyond cover")
    loss = sum(table[cell] for cell in failures)
    bound = sum(weights[:5]) + sum(weights[:6]) if max_loss else 0
    if loss != bound:
        raise ValueError("Open transport gap")
    return F(sum(weights) - loss, sum(weights))


def transport():
    """Called through the same isolated HiGHS environment as the inventory LP."""
    from scipy.optimize import linprog

    w = distributions()[0]
    support = [i for i, v in enumerate(w) if v]
    cells = list(product(support, repeat=2))
    budgets = [w[i] for i in support] * 2
    constraints = [[int(c[d] == i) for c in cells] for d in (0, 1) for i in support]
    for max_loss, name in ((True, "minimum"), (False, "maximum")):
        sign = 1 if max_loss else -1
        cost = [sign * int(feasible(i, j)) for i, j in cells]
        result = linprog(cost, A_eq=constraints, b_eq=budgets, bounds=(0, None), method="highs-ds")
        if not result.success:
            raise ValueError(result.message)
        table = dict(zip(cells, map(round, result.x), strict=True))
        p = certify(table, w, max_loss)
        print(name, p, f"{float(p):.8f} over {len(cells)} cells")
        yield name, p


def run(*args, data=None, cwd=HERE):
    return subprocess.run(args, input=data, cwd=cwd, check=True, stdout=subprocess.PIPE).stdout


def reference_draws():
    return "".join(f"{k} {j} {x} {y}\n" for k, j, x, y in draws(N, SEED)).encode()


def verify():
    reference = json.loads(OUT.read_text())
    cases = reference["cases"]
    payload = reference_draws()
    if hashlib.sha256(payload).hexdigest() != reference["sha256"]:
        raise ValueError("Reference draws changed")
    if counts(run(STREAM, data=payload), cases) != {
        k: (r["true"], r["false"]) for k, r in cases.items()
    }:
        raise ValueError("Native counter differs on the same draws")
    target = exact() | dict(transport())
    calculated = counts(run(FAST), target, ratio=True)
    for key, (good, bad) in calculated.items():
        if F(good, good + bad) != target[key]:
            raise ValueError(f"Changed exact result for {key}")
    # Same seed label, different generator. This is a smoke test, not a proof of sampling.
    sampled = counts(run(FAST, "sample", str(N), str(SEED)), cases, ratio=True)
    for key, (good, bad) in sampled.items():
        p = target[key]
        if good + bad != N or (good - p * N) ** 2 > 36 * N * p * (1 - p):
            raise ValueError(f"Sampling check failed for {key}")
    print(f"Matched {N} shared draws, {len(target)} exact probabilities and two LP certificates.")


def benchmark(repeats):
    if repeats < 1:
        raise ValueError("At least one timing required")
    payload = reference_draws()
    commands = {
        "original": lambda: run(sys.executable, HERE / "posterior.py"),
        "interpreted": lambda: run(
            "lake", "env", "lean", "--run", "CountPosterior.lean", data=payload, cwd=PROOFS
        ),
        "compiled": lambda: run(STREAM, data=payload),
        "native_sample": lambda: run(FAST, "sample", str(N), str(SEED)),
        "native_exact": lambda: run(FAST),
        "python_exact": lambda: run(
            sys.executable, "-c", "from posterior import exact;print(exact())"
        ),
    }
    times = {key: [] for key in commands}
    for rep in range(repeats):
        output = {}
        for key in reversed(commands) if rep % 2 else commands:
            start = perf_counter()
            output[key] = commands[key]()
            times[key].append(perf_counter() - start)
        if output["interpreted"] != output["compiled"]:
            raise ValueError("Counters disagree on shared inputs")
    for key, values in times.items():
        print(key, f"median {median(values):.5f}s", " ".join(f"{x:.5f}" for x in values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=int, required=True, metavar="REPEATS")
    benchmark(parser.parse_args().benchmark)
