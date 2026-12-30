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


def build(work):
    """Compile the actual checked declarations, in isolation from the Lake build."""
    work = work.resolve()
    target = work / "ResearchLab" / "Economics"
    target.mkdir(exist_ok=True, parents=True)
    env = dict(os.environ, LEAN_PATH=str(work))
    (work / "Main.lean").write_bytes(DRIVER.read_bytes())
    times = {}
    for mod in MODULES:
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
        ["leanc", "-O3", "-o", "trips", *(name + ".c" for name in MODULES), "Main.c"],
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    if args.freeze:
        freeze(args.work.resolve())
