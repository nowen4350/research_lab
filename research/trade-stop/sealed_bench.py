"""Linux, one CPU. Write a fresh private receipt, never overwrite a timing run."""

import argparse
import ctypes as c
import json
import os
import platform
import random
import signal
import subprocess
import tempfile
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

from sealed_market import METHODS, direct, exhaustive, linear, maxsat, verify, workloads

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE = ROOT / "proofs/ResearchLab/Economics/SlotAuction.lean"


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def compile_rules(tmp):
    text = (
        CORE.read_text()
        .split("-- Begin compiled settlement\n")[1]
        .split("-- End compiled settlement")[0]
    )
    src = tmp / "Driver.lean"
    src.write_text("import Std\n" + text + (HERE / "sealed_driver.lean.in").read_text())
    run("lean", "--root", tmp, "-c", tmp / "main.c", src)
    generated = (tmp / "main.c").read_text().split(" = lean_io_mono_nanos_now();")
    if len(generated) != 3 or " = l_runBooks(" not in generated[1]:
        raise RuntimeError("Check native Lean timer boundaries")
    run("leanc", "-O3", "-o", tmp / "lean", tmp / "main.c")
    run("cc", "-std=c11", "-O3", "-shared", "-fPIC", HERE / "sealed_path.c", "-o", tmp / "ref.so")
    lib = c.CDLL(str(tmp / "ref.so"))
    lib.batch.argtypes = [c.c_void_p, c.c_size_t, c.c_size_t, c.c_size_t, c.c_void_p, c.c_void_p]
    lib.batch.restype = c.c_uint64
    return lib


def native(tmp, books, loops=0):
    path = tmp / "books"
    path.write_text("".join(" ".join(map(str, x)) + "\n" for x in books))
    output = run(tmp / "lean", path, str(loops))
    if loops:
        check, ns = map(int, output.split())
        return check, ns
    return [list(map(int, row.split())) for row in output.splitlines()]


def reference(lib, books):
    n = len(books[0])
    if n > 128 or any(len(b) != n or any(not 0 <= v <= 10 for v in b) for b in books):
        raise ValueError("Out of benchmark domain")
    arr = c.c_uint32 * (len(books) * n)
    inp = arr(*(x for book in books for x in book))
    out, scratch = arr(), (c.c_uint32 * n)()

    def evaluate(k):
        return lib.batch(inp, len(books), n, k, out, scratch)

    evaluate(1)
    return [[int(x) for x in out[i * n : (i + 1) * n]] for i in range(len(books))], evaluate


def check_small(tmp, lib):
    books = exhaustive()
    rows = native(tmp, books)
    for bids, y in zip(books, rows, strict=True):
        verify(bids, y, brute=True)
        if direct(bids) != y:
            raise ValueError("Python mismatch")
    for n in range(7):
        subset = [b for b in books if len(b) == n]
        if reference(lib, subset)[0] != [direct(b) for b in subset]:
            raise ValueError("C mismatch")
    return len(books)


def invoice_total(result):
    # A warm simplex basis can pick a different tied schedule. Revenue is
    # welfare minus the sum of bidder surpluses, both invariant at an optimum.
    return sum(x - 1 for x in result if x)


def check_set(books, ys):
    for b, y in zip(books, ys, strict=True):
        verify(b, y)
    return sum(map(invoice_total, ys))


def at_size(tmp, lib, books, rng):
    n = len(books[0])
    outputs = {}
    times = {}

    def alarm(*_):
        raise TimeoutError("RC2 warmup")

    signal.signal(signal.SIGALRM, alarm)
    funcs = {"lp": linear(n), "labels": linear(n, True), "rc2": maxsat(n), "python": direct}
    outputs["lean"] = native(tmp, books)
    outputs["c"], c_batch = reference(lib, books)
    for name, f in funcs.items():
        if name == "rc2":
            signal.alarm(60)
        try:
            outputs[name] = [f(b) for b in books]
        except TimeoutError:
            if name != "rc2":
                raise
            outputs[name] = None
        finally:
            signal.alarm(0)
    checks = {k: check_set(books, out) for k, out in outputs.items() if out is not None}
    keys = [k for k in METHODS if k in checks]

    def timed(name, k):
        if name == "lean":
            check, elapsed = native(tmp, books, k)
        elif name == "c":
            start = perf_counter_ns()
            check = c_batch(k)
            elapsed = perf_counter_ns() - start
        else:
            f = funcs[name]
            check = 0
            start = perf_counter_ns()
            for _ in range(k):
                for b in books:
                    check += invoice_total(f(b))
            elapsed = perf_counter_ns() - start
        if check != k * checks[name] or elapsed <= 0:
            raise ValueError((n, name, k, check, checks[name], elapsed))
        return elapsed

    for name in keys:
        k = 1
        while (elapsed := timed(name, k)) < 5_000_000:
            if k >= 1 << 22:
                raise RuntimeError("Failed to time run")
            k *= 2
        times[name] = dict(loops=k, warmup_ns=elapsed, ns=[])
    order = []
    for _ in range(7):
        rng.shuffle(keys)
        order.append(keys[:])
        for name in keys:
            entry = times[name]
            entry["ns"].append(timed(name, entry["loops"]))
    # Validate the actual stateful solve interfaces after all warm basis updates.
    for name, f in funcs.items():
        if name in checks:
            check_set(books, [f(b) for b in books])
    return dict(books=books, outputs=outputs, times=times, order=order)


def benchmark(tmp):
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    lib = compile_rules(tmp)
    small = check_small(tmp, lib)
    print(small, "exhaustive books checked", flush=True)
    rng = random.Random(4081)
    samples = {}
    for n, books in workloads().items():
        samples[str(n)] = at_size(tmp, lib, books, rng)
        print(n, "bids complete", flush=True)
    proof = []
    for _ in range(3):
        start = perf_counter_ns()
        run("lean", "--root", ROOT / "proofs", CORE)
        proof.append(perf_counter_ns() - start)
    cpu_name = next(
        s.split(":", 1)[1].strip()
        for s in Path("/proc/cpuinfo").read_text().splitlines()
        if s.startswith("model name")
    )
    return dict(
        cpu=cpu,
        processor=cpu_name,
        lean=run("lean", "--version").strip(),
        cc=run("cc", "--version").splitlines()[0],
        python=platform.python_version(),
        packages={k: version(k) for k in ("highspy", "numpy", "python-sat")},
        checked=small,
        core_check_ns=proof,
        samples=samples,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    path = parser.parse_args().path
    with tempfile.TemporaryDirectory() as temp:
        record = benchmark(Path(temp))
    with path.open("x") as f:
        f.write(json.dumps(record, separators=(",", ":")) + "\n")
