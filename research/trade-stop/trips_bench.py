"""Independent integer solver controls, timed from parsed inputs through returned plans."""

import ctypes
import json
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

import highspy as hi
import ortools
import trips
from ortools.sat.python import cp_model


class Highs:
    """Keep a single model and replace costs, quantities and caps on each call."""

    def __init__(self, strict):
        self.h = h = hi.Highs()
        for name, value in [("output_flag", False), ("threads", 1), ("time_limit", 0.5)]:
            self.ok(h.setOptionValue(name, value))
        if strict:
            self.ok(h.setOptionValue("mip_rel_gap", 0.0))
            self.ok(h.setOptionValue("mip_abs_gap", 0.0))
        for _ in range(2):
            self.ok(h.addCol(1, 0, 1, 0, [], []))
        for i in range(2):
            self.ok(h.changeColIntegrality(i, hi.HighsVarType.kInteger))
        self.ok(h.addRow(-hi.kHighsInf, 1, 2, [0, 1], [1.0, 1.0]))
        self.ok(h.addRow(1, hi.kHighsInf, 2, [0, 1], [1.0, 1.0]))

    @staticmethod
    def ok(status):
        if status != hi.HighsStatus.kOk:
            raise RuntimeError(status)

    def __call__(self, row):
        a, b, u, v, t, x, y, d = row
        h = self.h
        self.ok(h.changeColBounds(0, 0, x))
        self.ok(h.changeColBounds(1, 0, y))
        self.ok(h.changeColCost(0, u))
        self.ok(h.changeColCost(1, v))
        self.ok(h.changeCoeff(1, 0, a))
        self.ok(h.changeCoeff(1, 1, b))
        self.ok(h.changeRowBounds(0, -hi.kHighsInf, t))
        self.ok(h.changeRowBounds(1, d, hi.kHighsInf))
        if h.run() == hi.HighsStatus.kError:
            return "error"
        status = h.getModelStatus()
        if status == hi.HighsModelStatus.kInfeasible:
            return None
        if status != hi.HighsModelStatus.kOptimal:
            return h.modelStatusToString(status)
        values = h.getSolution().col_value
        i, j = map(round, values)
        if abs(values[0] - i) > 1e-6 or abs(values[1] - j) > 1e-6:
            return "nonintegral"
        return i, j


def cp(row):
    a, b, u, v, t, x, y, d = row
    model = cp_model.CpModel()
    i = model.new_int_var(0, x, "X")
    j = model.new_int_var(0, y, "Y")
    model.add(i + j <= t)
    model.add(a * i + b * j >= d)
    model.minimize(u * i + v * j)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = 0.5
    status = s.solve(model)
    if status == cp_model.INFEASIBLE:
        return None
    if status != cp_model.OPTIMAL:
        return s.status_name(status)
    return s.value(i), s.value(j)


NATIVE = trips.HERE / "trips_native.cpp"


def fib(k):
    b, a = 0, 1
    for _ in range(k):
        b, a = a, b + a
    return a, b, a + b, a


def difficult(k):
    a, b, u, v = fib(k)
    if b * u != a * v + 1:
        raise ValueError("adjacent fractions needed")
    t = 2 * b + 30
    return [
        (a, b, u, v, t, t, t, a * x + b * y) for x, y in [(b - 1, 0), (b - 1, 17), (b // 2, 23)]
    ]


def groups():
    return {
        "varied": list(trips.varied())[:64],
        "w233": difficult(13),
        "w1597": difficult(17),
        "w10946": difficult(21),
        "w75025": difficult(25),
    }


def c_runner(work):
    lib = work / "libtrips.so"
    subprocess.run(
        ["g++", "-std=c++17", "-O3", "-fPIC", "-ftrapv", "-shared", NATIVE, "-o", lib], check=True
    )
    run = ctypes.CDLL(str(lib)).elapsed
    t = ctypes.c_int64
    ptr = ctypes.POINTER(t)
    run.argtypes = [ptr, t, t, t, ptr]
    run.restype = t

    def prepare(rows, blocks):
        if any(
            min(r) < 0 or max(r[:4]) > 200000 or max(r[4:7]) > 200000 or r[7] > 20000000000
            for r in rows
        ):
            raise ValueError("outside control range")
        data = (t * (len(rows) * 8))(*(v for row in rows for v in row))
        result = (t * (len(rows) * 2))()

        def execute(loops):
            dt = run(data, len(rows), loops, blocks, result)
            return dt, [
                None if i == -1 else [i, j] for i, j in zip(result[::2], result[1::2], strict=True)
            ]

        return execute

    return prepare


def py_runner(fn, rows):
    def call(loops):
        begin = time.perf_counter_ns()
        for _ in range(loops):
            result = [fn(row) for row in rows]
        return time.perf_counter_ns() - begin, result

    return call


def lean_runner(binary, path, rows):
    def run(count):
        return subprocess.check_output([binary, path, str(count)], text=True)

    outs = []
    for r, line in zip(rows, run(0).splitlines(), strict=True):
        if line.endswith(" -"):
            outs.append(None)
        else:
            _, i, j, _ = map(int, line.split())
            outs.append([i, j] if r == trips.normalize(r) else [j, i])
    checksum = sum(
        0 if z is None else 1 + row[2] * z[0] + row[3] * z[1]
        for z, row in zip(outs, rows, strict=True)
    )

    def execute(loops):
        ns, total = map(int, run(loops).split())
        if total != loops * checksum:
            raise ValueError("Lean and timed batch disagree")
        return ns, outs

    return execute


def solve_group(rows, work, native, rng):
    path = work / "rows"
    path.write_bytes(trips.encode(rows))
    methods = {
        "cpp_scan": native(rows, 0),
        "cpp_blocks": native(rows, 1),
        "lean_prefix": lean_runner(work / "prefix" / "trips", path, rows),
        "lean_blocks": lean_runner(work / "blocks" / "trips", path, rows),
        "cp_sat": py_runner(cp, rows),
        "highs": py_runner(Highs(False), rows),
        "highs_zero": py_runner(Highs(True), rows),
    }
    recorded = {}
    for key, fn in methods.items():
        # Warm up and size cheap loops to at least 3 ms per batch.
        loops = 1
        dt, _ = fn(loops)
        while (
            (key.startswith("lean") or key.startswith("cpp")) and dt < 3_000_000 and loops < 1048576
        ):
            loops *= 4
            dt, _ = fn(loops)
        recorded[key] = dict(loops=loops, ns=[], answers=[], which=[])
    order = []
    for _ in range(7):
        order.append(rng.sample(list(methods), len(methods)))
        for k in order[-1]:
            rec = recorded[k]
            dt, plans = methods[k](rec["loops"])
            if plans not in rec["answers"]:
                rec["answers"].append(plans)
            rec["ns"].append(dt)
            rec["which"].append(rec["answers"].index(plans))
    return dict(rows=rows, methods=recorded, order=order)


def stamp():
    files = [
        Path(__file__),
        NATIVE,
        trips.HERE / "trips_driver.lean.in",
        *(trips.LIB / (name + ".lean") for name in (*trips.MODULES, "FloorMinimum", "TripBlocks")),
    ]
    return {p.name: trips.digest(p.read_bytes()) for p in files}


def main(work):
    work = work.resolve()
    work.mkdir(exist_ok=True, parents=True)
    build = {}
    for name in ("prefix", "blocks"):
        build[name] = trips.build(work / name, blocks=name == "blocks")
        code = (work / name / "Main.c").read_text()
        if "batch" not in code or code.count("= lean_io_mono_nanos_now();") != 2:
            raise ValueError("unexpected timer")
    native = c_runner(work)
    res = {
        "source_hashes": stamp(),
        "versions": {
            "lean": subprocess.check_output(["lean", "--version"], text=True).strip(),
            "cpp": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
            "python": platform.python_version(),
            "highs": hi.Highs().version(),
            "ortools": ortools.__version__,
        },
        "machine": {
            "cpu": next(
                line.split(":")[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            "affinity": sorted(trips.os.sched_getaffinity(0)),
        },
        "build_ns": build,
        "groups": {},
    }
    rng = random.Random(30411)
    for name, rows in groups().items():
        print(name, time.asctime(), flush=True)
        g = solve_group(rows, work, native, rng)
        res["groups"][name] = g
        print(
            {
                k: round(statistics.median(v["ns"]) / v["loops"] / len(rows) / 1000, 4)
                for k, v in g["methods"].items()
            },
            flush=True,
        )
        (work / "observations.json").write_text(json.dumps(res, indent=2) + "\n")
    print("complete", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
