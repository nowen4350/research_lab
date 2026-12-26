"""Sample finite populations in Python, then let Lean count successful draws."""

import argparse
import hashlib
import json
from bisect import bisect_right
from fractions import Fraction as F
from itertools import accumulate
from math import comb
from pathlib import Path
from random import Random
from subprocess import run

HERE = Path(__file__).parent
OUT = HERE / "posterior.json"
SEED = 4332026
N = 100_000


def update(prior, size, inspected, found):
    """Integer prior weights indexed by the number of qualified (or failed) lots."""
    if not 0 <= found <= inspected <= size or len(prior) > size + 1 or min(prior) < 0:
        raise ValueError("Invalid audit")
    weights = [w * comb(k, found) * comb(size - k, inspected - found) for k, w in enumerate(prior)]
    if not sum(weights):
        raise ValueError("Observation has zero prior probability")
    return weights


def distributions():
    lots = update([1] * 21, 20, 4, 2)
    signers = update([1] * 11, 50, 10, 1)
    tilted = update([2**k for k in range(11)], 50, 10, 1)
    return lots, signers, tilted


def draws(n, seed):
    if n <= 0:
        raise ValueError("At least one draw required")
    rng = Random(seed)
    lots, signers, tilted = distributions()
    tables = [list(accumulate(w)) for w in (lots, lots, signers, tilted)]
    for _ in range(n):
        yield tuple(bisect_right(c, rng.randrange(c[-1])) for c in tables)


def feasible(k, j):
    """Independent interval check from each bill, choosing the least feasible A."""
    lower = max(0, -((1_000_000 * k - 390_000_000) // 720))
    return lower <= 1_000_000 and 5250 * lower <= 2_770_000_000 + 7_000_000 * j


def exact():
    lots, signers, tilted = distributions()

    def probability(weights, rule):
        return F(sum(w for k, w in enumerate(weights) if rule(k)), sum(weights))

    return {
        "copper": probability(lots, lambda k: 1_000_000 * k >= 10_114_320),
        "together": probability(lots, lambda k: feasible(k, k)),
        "independent": sum(
            F(w, sum(lots)) * probability(lots, lambda j, k=k: feasible(k, j))
            for k, w in enumerate(lots)
        ),
        "opposite": probability(lots, lambda k: feasible(k, 20 - k)),
        "signers": probability(signers, lambda x: 6 * x < 50),
        "tilted": probability(tilted, lambda x: 6 * x < 50),
    }


def compare(n, seed):
    data = bytearray()
    expected = exact()
    check = [0] * len(expected)
    for k, j, x, y in draws(n, seed):
        data.extend(f"{k} {j} {x} {y}\n".encode())
        flags = (
            feasible(k, 0),
            feasible(k, k),
            feasible(k, j),
            feasible(k, 20 - k),
            6 * x < 50,
            6 * y < 50,
        )
        for i, flag in enumerate(flags):
            check[i] += flag
    result = run(
        ["lake", "env", "lean", "--run", "CountPosterior.lean"],
        cwd=HERE.parents[1] / "proofs",
        input=bytes(data),
        stdout=-1,
        check=True,
    )
    cases = {}
    for line, (key, p), tally in zip(
        result.stdout.decode().splitlines(), expected.items(), check, strict=True
    ):
        name, yes, no = line.split()
        yes, no = int(yes), int(no)
        if (name, yes, no) != (key, tally, n - tally):
            raise ValueError(f"Lean and Python tallies differ for {key}")
        cases[key] = {"true": yes, "false": no, "exact": str(p)}
        print(f"{key:12} {yes:6} true {no:6} false  sampled {yes / n:.6f} exact {float(p):.6f}")
    return {"n": n, "seed": seed, "sha256": hashlib.sha256(data).hexdigest(), "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=N)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    reference = (args.draws, args.seed) == (N, SEED)
    if args.write and not reference:
        parser.error("Only the reference run can be saved")
    results = compare(args.draws, args.seed)
    if args.write:
        OUT.write_text(json.dumps(results, indent=2) + "\n")
    elif reference and json.loads(OUT.read_text()) != results:
        raise ValueError("Changed posterior draws or counts")
