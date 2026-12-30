"""Exact tests for trips with two sizes. Inputs are synthetic and deterministic."""

import argparse
import hashlib
import itertools
import json
import os
import random
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = ROOT / "proofs" / "ResearchLab" / "Economics"
MODULES = ("TripSpec", "TripSearch", "TripFraction", "TripPlanner")
DRIVER = HERE / "trips_driver.lean.in"
LOCK = HERE / "trips-lock.json"
Case = tuple[int, int, int, int, int, int, int, int]


def grid():
    """Two capacities, two prices, total cap, type caps and demand."""
    return itertools.product(*([range(1, 5)] * 4), *([range(4)] * 3), range(14))


def varied():
    rng = random.Random(20261229)
    for _ in range(4096):
        a, b, u, v = (rng.randint(1, 128) for _ in range(4))
        t = rng.randint(1, 10000)
        x = rng.randint(0, t)
        y = rng.randint(0, t)
        top = a * x + b * min(y, t - x) if a >= b else b * y + a * min(x, t - y)
        d = rng.randint(0, top + max(a, b))
        yield a, b, u, v, t, x, y, d


def encode(rows):
    return "".join(" ".join(map(str, c)) + "\n" for c in rows).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    return {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes())
        for p in [*(LIB / (name + ".lean") for name in MODULES), DRIVER]
    }


def build(work, blocks=False):
    """Compile the actual checked declarations, in isolation from the Lake build."""
    work = work.resolve()
    target = work / "ResearchLab" / "Economics"
    target.mkdir(exist_ok=True, parents=True)
    env = dict(os.environ, LEAN_PATH=str(work))
    main = DRIVER.read_text()
    modules = MODULES
    if blocks:
        # The first algorithm's width is printed for diagnostics outside timed batches.
        modules = (*MODULES[:-1], "FloorMinimum", "TripBlocks")
        main = main.replace(
            "import ResearchLab.Economics.TripPlanner",
            "import ResearchLab.Economics.TripBlocks\nimport ResearchLab.Economics.TripFraction",
        )
        if main.count("(solve c.menu c.order)") != 2:
            raise ValueError("expected both driver calls")
        main = main.replace("(solve c.menu c.order)", "(Blocks.solve c.menu c.order)")
    (work / "Main.lean").write_text(main)
    times = {}
    for mod in modules:
        start = time.perf_counter_ns()
        subprocess.run(
            [
                "lean",
                "-c",
                work / (mod + ".c"),
                "-o",
                target / (mod + ".olean"),
                LIB / (mod + ".lean"),
            ],
            check=True,
            cwd=ROOT / "proofs",
            env=env,
        )
        times[mod] = time.perf_counter_ns() - start
    start = time.perf_counter_ns()
    subprocess.run(["lean", "-c", "Main.c", "Main.lean"], check=True, cwd=work, env=env)
    subprocess.run(
        ["leanc", "-O3", "-o", "trips", *(name + ".c" for name in modules), "Main.c"],
        cwd=work,
        check=True,
        env=env,
    )
    times["driver_and_native_build"] = time.perf_counter_ns() - start
    return times


def predictions(work):
    saved = {"sources": sources(), "cases": {}}
    for name, make in [("grid", grid), ("varied", varied)]:
        data = encode(make())
        path = work / (name + ".txt")
        path.write_bytes(data)
        out = subprocess.check_output([work / "trips", path, "0"])
        (work / (name + ".out")).write_bytes(out)
        count = data.count(b"\n")
        if not count or out.count(b"\n") != count:
            raise ValueError("missing predictions")
        saved["cases"][name] = dict(
            rows=count, input_sha256=digest(data), answer_sha256=digest(out)
        )
    return saved


def freeze(work):
    if LOCK.exists():
        raise FileExistsError(LOCK)
    obj = predictions(work)
    with LOCK.open("x") as writer:
        json.dump(obj, writer, indent=2)
        writer.write("\n")
    print(obj["cases"])


def normalize(row: Case) -> Case:
    a, b, u, v, t, x, y, d = row
    return (b, a, v, u, t, y, x, d) if a * v > b * u else row


def direct(row: Case):
    a, b, u, v, t, x, y, d = row
    return min(
        (
            u * i + v * j
            for i in range(x + 1)
            for j in range(y + 1)
            if i + j <= t and a * i + b * j >= d
        ),
        default=None,
    )


def sweep(row: Case):
    """All counts of the original first type. No exchange or cost sorting."""
    a, b, u, v, t, x, y, d = row
    best = None
    for i in range(min(t, x) + 1):
        j = max(0, -((a * i - d) // b))
        if j <= y and i + j <= t:
            cost = i * u + j * v
            if best is None or cost < best:
                best = cost
    return best


def brute_width(row: Case):
    a, b, u, v, *_ = normalize(row)
    for p in range(1, b + 1):
        if (a * p + b - 1) // b <= u * p // v:
            return p
    raise AssertionError("a/b itself must be available")


def parse(row: Case, raw: str):
    a, b, u, v, t, x, y, d = normalize(row)
    w, *z = raw.split()
    if z == ["-"]:
        return int(w), None
    i, j, bill = map(int, z)
    if not (
        0 <= i <= x and 0 <= j <= y and i + j <= t and a * i + b * j >= d and i * u + j * v == bill
    ):
        raise ValueError(f"illegal plan for {row}: {raw}")
    return int(w), bill


def score(work):
    frozen = json.loads(LOCK.read_text())
    if frozen["sources"] != sources():
        raise ValueError("the proof or driver has changed")
    result = {}
    for name, make, oracle in [("grid", grid, direct), ("varied", varied, sweep)]:
        pin = frozen["cases"][name]
        out = (work / (name + ".out")).read_bytes()
        if digest(out) != pin["answer_sha256"] or digest(encode(make())) != pin["input_sha256"]:
            raise ValueError(f"input or prediction digest differs for {name}")
        widths = []
        feasible = 0
        for row, line in zip(make(), out.decode().splitlines(), strict=True):
            width, price = parse(row, line)
            expected = oracle(row)
            if expected != price or brute_width(row) != width:
                raise ValueError(f"disagreement {name}: {row}, {line}, {expected}")
            feasible += price is not None
            widths.append(width)
        if not widths or len(widths) != pin["rows"]:
            raise ValueError("wrong number of examples")
        widths.sort()
        result[name] = dict(
            rows=len(widths),
            feasible=feasible,
            impossible=len(widths) - feasible,
            one=widths.count(1),
            median=widths[(len(widths) - 1) // 2],
            p95=widths[(95 * len(widths) - 1) // 100],
            max=max(widths),
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    if args.freeze:
        freeze(args.work.resolve())
    else:
        print(json.dumps(score(args.work.resolve()), indent=2))
