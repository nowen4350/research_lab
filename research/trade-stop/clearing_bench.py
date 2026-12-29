"""Rebuild the native timing comparison. Run on Linux with cc, lean and leanc."""

import argparse
import ctypes as c
import json
import os
import platform
import random
import statistics
import subprocess
import tempfile
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GRID = list(product(range(1, 33), range(1, 9), range(1, 33)))
EXACT = [F(m * 256, 256 + m * u) for m, u, _ in GRID]
TRUTH = [w <= x for x, (_, _, w) in zip(EXACT, GRID, strict=True)]
STEPS = [-1, 0, 1, 2, 4, 8, 16, 32, 64]


def run(*args):
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE, check=False)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def build(tmp):
    code = (ROOT / "proofs/Studies/Clearing.lean").read_text()
    bit = code[code.index("def buy ") : code.index("theorem buy_iff")]
    src = tmp / "Main.lean"
    src.write_text(
        'local notation "ℕ" => Nat\n' + bit + (HERE / "clearing_bench.lean.in").read_text()
    )
    run("lean", "--root", tmp, "-c", tmp / "main.c", src)
    emitted = (tmp / "main.c").read_text().split(" = lean_io_mono_nanos_now();")
    if len(emitted) != 3 or " = l_tally(" not in emitted[1]:
        raise RuntimeError("Check timing boundaries in Lean C output")
    run("leanc", "-O3", "-o", tmp / "main", tmp / "main.c")
    run(
        "/usr/bin/cc",
        "-std=c11",
        "-O3",
        "-fno-fast-math",
        "-ffp-contract=off",
        "-shared",
        "-fPIC",
        HERE / "clearing_bench.c",
        "-o",
        tmp / "compare.so",
    )
    lib = c.CDLL(str(tmp / "compare.so"))
    ptr, count = c.c_void_p, c.c_size_t
    lib.evaluate.argtypes = [ptr, count, c.c_int, ptr, ptr]
    lib.evaluate.restype = None
    lib.count.argtypes = [ptr, count, c.c_int, count]
    lib.count.restype = c.c_uint64
    return lib


def measure(tmp):
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    lib = build(tmp)
    n = len(GRID)
    arr = ((c.c_uint32 * 3) * n)(*(tuple(t) for t in GRID))
    samples = {}
    summary = {}
    for method in STEPS:
        xs = (c.c_double * n)()
        bits = (c.c_int * n)()
        lib.evaluate(arr, n, method, xs, bits)
        wrong = [i for i in range(n) if bits[i] != TRUTH[i]]
        if method < 1 and wrong:
            raise ValueError(wrong[:3])
        summary[str(method)] = dict(
            yes=sum(bits),
            wrong=len(wrong),
            wrong_ties=sum(EXACT[i] == GRID[i][2] for i in wrong),
            max_error=None
            if method < 0
            else max(float(abs(F(xs[i]) - EXACT[i])) for i in range(n)),
        )
    result = run(tmp / "main", "1").split()
    if result[2] != "".join(str(int(x)) for x in TRUTH):
        raise ValueError("Lean predicate mismatch")
    summary["lean"] = dict(yes=sum(TRUTH), wrong=0, wrong_ties=0, max_error=None)

    def timed(method, loops):
        if method == "lean":
            result = run(tmp / "main", str(loops)).split()
            y, elapsed = int(result[0]), int(result[1])
        else:
            t = perf_counter_ns()
            y = lib.count(arr, n, int(method), loops)
            elapsed = perf_counter_ns() - t
        if y != summary[method]["yes"] * loops or elapsed <= 0:
            raise ValueError((method, loops, y, elapsed))
        return elapsed

    keys = list(summary)
    for k in keys:
        loops = 1
        while (elapsed := timed(k, loops)) < 10_000_000:
            if loops >= 4096:
                raise RuntimeError("Clock failed to enclose work")
            loops *= 2
        samples[k] = {"loops": loops, "ns": [], "warmup_ns": elapsed}
    rng = random.Random(2912)
    for _ in range(9):
        rng.shuffle(keys)
        for k in keys:
            samples[k]["ns"].append(timed(k, samples[k]["loops"]))
    for k, rec in samples.items():
        scale = rec["loops"] * n
        summary[k]["ns_per_query"] = [
            round(f(rec["ns"]) / scale, 3) for f in (min, statistics.median, max)
        ]
    return dict(
        triples=n,
        yes=sum(TRUTH),
        ties=sum(x == w for x, (_, _, w) in zip(EXACT, GRID, strict=True)),
        cpu=cpu,
        arch=platform.machine(),
        cc=run("/usr/bin/cc", "--version").splitlines()[0],
        lean=run("lean", "--version"),
        summary=summary,
        samples=samples,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        result = measure(Path(tmp))
    with args.output.open("x") as out:
        out.write(json.dumps(result, indent=2) + "\n")
    print(result["summary"])
