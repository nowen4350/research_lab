"""Compare a structured proof to two general SAT solvers on identical binary clauses."""

import argparse
import json
import os
import random
import subprocess
import tempfile
import time
from pathlib import Path

import trips
import trips_report

DRIVER = trips.HERE / "trips_sat.lean.in"
SAVED = trips.HERE / "trips-sat.json"
CONTROL = trips.HERE / "trips_kissat.c"
MODULES = ["TripSpec", "TripSearch", "FloorMinimum", "TripBlocks", "TripRange", "TripSAT"]


def compile_app(work):
    obj = work / "ResearchLab" / "Economics"
    obj.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LEAN_PATH=str(work))
    for name in MODULES:
        subprocess.run(
            [
                "lean",
                "-o",
                obj / (name + ".olean"),
                "-c",
                work / (name + ".c"),
                trips.LIB / (name + ".lean"),
            ],
            check=True,
            cwd=trips.ROOT / "proofs",
            env=env,
        )
    (work / "SatApp.lean").write_bytes(DRIVER.read_bytes())
    subprocess.run(["lean", "-c", "SatApp.c", "SatApp.lean"], check=True, cwd=work, env=env)
    subprocess.run(
        ["leanc", "-O3", "-o", "sat", *(n + ".c" for n in MODULES), "SatApp.c"],
        check=True,
        cwd=work,
        env=env,
    )


def formula(row, cash):
    """Independent threshold encoding. 2i+1 means x>=i, 2i+2 means y>=i."""
    a, b, u, v, t, x, y, d = row
    out = []
    for cap, z in [(x, 1), (y, 2)]:
        end = z + 2 * (cap + 1)
        out.extend([(z, z), (-end, -end)])
        out.extend([(-i - 2, i) for i in range(z, end, 2)])
    for i in range(x + 1):
        floor = min(y + 1, max(0, -((a * i - d) // b)))
        out.append((2 * i + 3, 2 * floor + 2))
    for i in range(x + 1):
        ceiling = max(-1, min(y, t - i, (cash - u * i) // v))
        out.append((-2 * i - 1, -2 * (ceiling + 1) - 2))
    return out


def models(f, lits):
    return all(i in lits or j in lits for i, j in f)


def as_literals(row, pair):
    x, y = pair
    return {
        z + 2 * i if i <= count else -(z + 2 * i)
        for z, count, limit in ((1, x, row[5]), (2, y, row[6]))
        for i in range(limit + 2)
    }


def menu_cases():
    rng = random.Random(12028)
    rows = []
    for _ in range(48):
        a, b, u, v = (rng.randrange(1, 81) for _ in range(4))
        t = rng.randrange(1, 64)
        x, y = rng.randint(0, t), rng.randint(0, t)
        d = rng.randint(0, max(a, b) * t)
        row = trips.normalize((a, b, u, v, t, x, y, d))
        rows.append((row, rng.randint(0, max(u, v) * t)))
    yield "small", rows
    for k in (13, 17, 21):
        rows = []
        for row in trips_report.hard(k):
            optimal = trips.sweep(row)
            rows.extend([(row, optimal - 1), (row, optimal)])
        yield "w" + str(row[1]), rows


def render(rows, work, malformed=False):
    paths = []
    formulas = []
    for i, (row, cash) in enumerate(rows):
        inst = work / f"case{i}"
        clauses = formula(row, cash)
        if malformed:
            # An extra constraint can destroy satisfiability. The inspector must decline it.
            clauses.append((-1, -1))
        inst.write_bytes(trips.encode([(*row, cash), *clauses]))
        paths.append(inst)
        formulas.append(clauses)
    argv = work / "paths"
    argv.write_text("\n".join(map(str, paths)) + "\n")
    return argv, formulas, trips.digest(b"".join(p.read_bytes() for p in paths))


def sat_test(work, paths, formulas, rows, solvers):
    binary = work / "sat"

    def out():
        return subprocess.check_output([binary, paths, "answers", "0"], text=True).splitlines()

    targets = []
    for line, (row, cash), f in zip(out(), rows, formulas, strict=True):
        value = trips.sweep(row)
        target = value is not None and value <= cash
        targets.append(target)
        if line == "?" or (line != "-") != target:
            raise ValueError("Lean decision changed")
        if target:
            z = list(map(int, line.split()))
            if not models(f, as_literals(row, z)) or trips_report.assess(row, z, value) != "exact":
                raise ValueError("invalid Lean witness")
        for solver in solvers:
            with solver(bootstrap_with=f) as s:
                if s.solve() != target or target and not models(f, set(s.get_model())):
                    raise ValueError("SAT solver disagreement")
    render(rows, work, True)
    if out() != ["?"] * len(rows) or not rows:
        raise ValueError("mutated formula accepted")
    render(rows, work)
    return targets


def runner(work, paths, formulas, yes, method):
    def run(loops):
        if isinstance(method, str):
            dt, total = map(
                int, subprocess.check_output([work / "sat", paths, method, str(loops)]).split()
            )
        else:
            total = 0
            start = time.perf_counter_ns()
            for _ in range(loops):
                for f in formulas:
                    with method(bootstrap_with=f) as solver:
                        total += int(solver.solve())
            dt = time.perf_counter_ns() - start
        if total != loops * yes:
            raise ValueError("wrong decision count during timing")
        return dt

    return run


def native(work):
    import ctypes as ct

    import pysolvers

    # Promote the loaded library so the small C timing loop can use its exported functions.
    ct.CDLL(pysolvers.__file__, mode=ct.RTLD_GLOBAL)
    lib = work / "control.so"
    subprocess.run(["gcc", "-std=c11", "-O3", "-fPIC", "-shared", CONTROL, "-o", lib], check=True)
    run = ct.CDLL(str(lib)).measure
    ptr = ct.POINTER(ct.c_int)
    run.restype = ct.c_int64
    run.argtypes = [ptr, ct.c_int, ct.c_int, ct.c_int, ptr]

    def prepare(formulas, targets, only):
        flat = []
        for f in formulas:
            for i, j in f:
                flat.extend((i, j))
            flat.append(0)
        source = (ct.c_int * len(flat))(*flat)
        ans = (ct.c_int * len(targets))()

        def call(count):
            dt = run(source, len(formulas), count, only, ans)
            if dt < 0 or list(ans) != targets:
                raise ValueError("direct solver decision changed")
            return dt

        return call

    return prepare


def timed(work, paths, formulas, targets, methods, rng, prepare):
    yes = sum(targets)
    tasks = {k: runner(work, paths, formulas, yes, v) for k, v in methods.items()}
    tasks["kissat_c"] = prepare(formulas, targets, 0)
    tasks["kissat_solve"] = prepare(formulas, targets, 1)
    rec = {}
    for key, fn in tasks.items():
        loops = 1
        while fn(loops) < 5_000_000 and loops < 65536:
            loops *= 2
        rec[key] = {"loops": loops, "batch_ns": []}
    for _ in range(7):
        for k in rng.sample(list(tasks), len(tasks)):
            rec[k]["batch_ns"].append(tasks[k](rec[k]["loops"]))
    for r in rec.values():
        r["median_us"] = trips_report.microseconds(r["batch_ns"], r["loops"] * len(formulas))
    return rec


def sources():
    return {
        p.name: trips.digest(p.read_bytes())
        for p in [Path(__file__), DRIVER, CONTROL, *(trips.LIB / (s + ".lean") for s in MODULES)]
    }


def run(benchmark):
    import pysat
    from pysat.solvers import Cadical300, Kissat404

    methods = {
        "lean_compact": "compact",
        "lean_inspect": "inspect",
        "kissat404": Kissat404,
        "cadical300": Cadical300,
    }
    rng = random.Random(88561)
    result = dict(sources=sources(), pysat=pysat.__version__, groups={})
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        compile_app(work)
        prepare = native(work)
        for name, rows in menu_cases():
            paths, formulas, digest = render(rows, work)
            targets = sat_test(work, paths, formulas, rows, [Kissat404, Cadical300])
            yes = sum(targets)
            prepare(formulas, targets, 0)(1)
            g = dict(cases=len(rows), yes=yes, clauses=sum(map(len, formulas)), inputs=digest)
            if benchmark:
                g["timing"] = timed(work, paths, formulas, targets, methods, rng, prepare)
            result["groups"][name] = g
            print(
                name,
                g["cases"],
                g["yes"],
                g["clauses"],
                {k: r["median_us"] for k, r in g.get("timing", {}).items()},
                flush=True,
            )
    return result


def check(record):
    if record["sources"] != sources():
        raise ValueError("implementation changed")
    rows = dict(menu_cases())
    if set(rows) != set(record["groups"]):
        raise ValueError("missing groups")
    for key, g in record["groups"].items():
        if g["cases"] != len(rows[key]) or not 0 < g["yes"] < g["cases"] or len(g["timing"]) != 6:
            raise ValueError("missing SAT conditions")
        for r in g["timing"].values():
            if trips_report.microseconds(r["batch_ns"], r["loops"] * g["cases"]) != r["median_us"]:
                raise ValueError("SAT timing changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", type=Path, help="write fresh timings to an unused output path")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.time:
        data = run(True)
        check(data)
        with args.time.open("x") as f:
            f.write(json.dumps(data, indent=2) + "\n")
    else:
        data = json.loads(SAVED.read_text())
        check(data)
        if args.replay:
            for g in data["groups"].values():
                del g["timing"]
            if data != run(False):
                raise ValueError("SAT checks changed")
        print("Checked 4 SAT groups and 24 timing cells.")
