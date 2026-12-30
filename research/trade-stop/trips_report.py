"""Audit the timings and replay both certified planners and their applications."""

import argparse
import ast
import itertools
import json
import os
import random
import statistics
import subprocess
import tempfile
from pathlib import Path

import trips
import trips_contest
import trips_range

RESULT = trips.HERE / "trips-results.json"
INPUTS = trips.HERE / "trips-inputs.json"
METHODS = ("cpp_scan", "cpp_blocks", "lean_prefix", "lean_blocks", "cp_sat", "highs", "highs_zero")


def stamp():
    paths = [
        trips.HERE / "trips_bench.py",
        trips.HERE / "trips_native.cpp",
        trips.DRIVER,
        *(trips.LIB / (s + ".lean") for s in (*trips.MODULES, "FloorMinimum", "TripBlocks")),
    ]
    return {p.name: trips.digest(p.read_bytes()) for p in paths}


def hard(k):
    a, b = 1, 0
    for _ in range(k):
        a, b = a + b, a
    t = 2 * b + 30
    if b * (a + b) != a * a + 1:
        raise ValueError("expected unit gap")
    return [
        (a, b, a + b, a, t, t, t, a * x + b * y) for x, y in [(b - 1, 0), (b - 1, 17), (b // 2, 23)]
    ]


def expected_groups():
    return dict(
        varied=list(itertools.islice(trips.varied(), 64)),
        w233=hard(13),
        w1597=hard(17),
        w10946=hard(21),
        w75025=hard(25),
    )


def assess(row, z, optimum):
    if z == "Time limit reached":
        return "timeout"
    if z is None and optimum is None:
        return "exact"
    if not isinstance(z, (tuple, list)) or len(z) != 2 or any(type(k) is not int for k in z):
        raise ValueError(f"unexpected solver output {z}")
    a, b, u, v, t, x, y, d = row
    i, j = z
    if not (0 <= i <= x and 0 <= j <= y and i + j <= t and i * a + j * b >= d):
        raise ValueError(f"infeasible solver plan {z}")
    price = i * u + j * v
    if optimum is None or price < optimum:
        raise ValueError("bad reference cost")
    if price == optimum:
        return "exact"
    if (price - optimum) * 10000 > price:
        raise ValueError("cost outside tolerance")
    return "gap"


def microseconds(ns, loops):
    if len(ns) != 7 or min(ns) <= 0 or loops <= 0:
        raise ValueError("wrong timing sample")
    return round(statistics.median(ns) / loops / 1000, 4)


def summarize(record, rows, key):
    methods = record["methods"]
    if set(methods) != set(METHODS) or [tuple(r) for r in record["rows"]] != rows:
        raise ValueError("missing timing condition")
    targets = list(map(trips.sweep, rows))
    result = {}
    for name, rec in methods.items():
        if len(rec["which"]) != 7 or set(rec["which"]) != set(range(len(rec["answers"]))):
            raise ValueError("missing answer batch")
        counts = dict(exact=0, gap=0, timeout=0)
        for ix in rec["which"]:
            for row, z, target in zip(rows, rec["answers"][ix], targets, strict=True):
                label = assess(row, z, target)
                if (
                    label == "gap"
                    and name != "highs"
                    or label == "timeout"
                    and name != "highs_zero"
                ):
                    raise ValueError("unexpected disagreement")
                counts[label] += 1
                if row == trips_range.CLOSE and name in ("highs", "cp_sat", "highs_zero"):
                    expected = [6, 201] if name == "highs" else [116, 23]
                    if z != expected:
                        raise ValueError("close-case plans changed")
        result[name] = {
            "batch_ns": rec["ns"],
            "loops": rec["loops"],
            **counts,
            "median_us": microseconds(rec["ns"], rec["loops"] * len(rows)),
        }
    return dict(name=key, rows=len(rows), methods=result)


def startup(data):
    r = next(trips.varied())
    if list(r) != data["row"] or set(data["answers"]) != set(data["ns"]) or len(data["ns"]) != 5:
        raise ValueError("wrong startup case")
    out = {}
    for key, times in data["ns"].items():
        answer = data["answers"][key]
        if key in ("prefix", "blocks"):
            if trips.parse(r, answer)[1] != trips.sweep(r):
                raise ValueError("startup price")
        elif assess(r, ast.literal_eval(answer), trips.sweep(r)) != "exact":
            raise ValueError("startup mismatch")
        out[key] = dict(ns=times, median_us=microseconds(times, 1))
    return out


def timings(raw):
    observed = json.loads((raw / "observations.json").read_text())
    if observed["source_hashes"] != stamp():
        raise ValueError("timed implementation changed")
    data = expected_groups()
    if set(observed["groups"]) != set(data):
        raise ValueError("missing group")
    out = []
    rng = random.Random(30411)
    for k, rows in data.items():
        g = observed["groups"][k]
        if g["order"] != [rng.sample(list(METHODS), len(METHODS)) for _ in range(7)]:
            raise ValueError("randomized batch ordering changed")
        out.append(summarize(g, rows, k))
    return dict(
        machine=observed["machine"],
        versions=observed["versions"],
        build_ns=observed["build_ns"],
        startup=startup(json.loads((raw / "startup.json").read_text())),
        groups=out,
    )


def compare(first, second):
    result = {}
    for name, gen in (("grid", trips.grid), ("varied", trips.varied)):
        a = (first / (name + ".out")).read_text().splitlines()
        b = (second / (name + ".out")).read_text().splitlines()
        ties = 0
        for row, x, y in zip(gen(), a, b, strict=True):
            if trips.parse(row, x) != trips.parse(row, y):
                raise ValueError("planners disagree on price, width or feasibility")
            ties += x != y
        result[name] = ties
    return result


def stress(work):
    a, b, u, v, *_ = hard(147)[0]
    demand = a * (b - 1) + 17 * b
    row = (a, b, u, v, demand, demand, demand, demand)
    inp = work / "large"
    inp.write_bytes(trips.encode([row]))
    out = subprocess.check_output([work / "trips", inp, "0"], text=True).strip()
    expected = (b, b - 1, 17, u * (b - 1) + 17 * v)
    if tuple(map(int, out.split())) != expected:
        raise ValueError("large example disagreement")
    return dict(width=b, x=b - 1, y=17, cost=expected[-1], depth_bound=2 * (b.bit_length() - 1) + 1)


def verify_inputs(raw):
    from data.evidence import anchors, archived

    docs = json.loads((trips.HERE / "trips-readings.json").read_text())["documents"]
    if len(docs) != 8:
        raise ValueError("incomplete bibliography")
    inputs = json.loads(INPUTS.read_text())["files"]
    if not inputs or any(
        trips.digest((raw / name).read_bytes()) != pin for name, pin in inputs.items()
    ):
        raise ValueError("incorrect input hash")
    for name, doc in docs.items():
        anchors(archived(raw, "task" if name == "contest" else name, doc), doc)
    print(
        f"Verified {len(docs)} archived documents and "
        f"{sum(len(x['checks']) for x in docs.values())} passages."
    )


def replay(raw, work):
    verify_inputs(raw)
    first = work / "prefix"
    second = work / "blocks"
    for d in [first, second]:
        trips.build(d, blocks=d == second)
    if trips.predictions(first) != json.loads(trips.LOCK.read_text()):
        raise ValueError("first predictions differ from lock")
    scores = trips.score(first)
    alt = trips.predictions(second)
    return dict(
        first=scores,
        second=alt["cases"],
        different_ties=compare(first, second),
        stress=stress(second),
        reserve=trips_range.report(work / "range.txt", second),
        transfer=trips_contest.contest(raw, second, work),
        timing=timings(raw),
    )


def check(report):
    lock = json.loads(trips.LOCK.read_text())
    if lock["sources"] != trips.sources() or json.loads(INPUTS.read_text())["benchmark"] != stamp():
        raise ValueError("changed source")
    for name, gen in (("grid", trips.grid), ("varied", trips.varied)):
        s = report["first"][name]
        if not (lock["cases"][name]["rows"] == s["rows"] == s["feasible"] + s["impossible"] > 0):
            raise ValueError("population changed")
        if trips.digest(trips.encode(gen())) != lock["cases"][name]["input_sha256"]:
            raise ValueError("test inputs changed")
    row = report["reserve"]
    for cash in range(79430, 79445):
        pair = trips_range.oracle(trips_range.CLOSE, cash)
        if row["thresholds"][str(cash)] != (None if pair is None else list(pair)):
            raise ValueError("threshold changed")
    if report["stress"]["depth_bound"] != 201 or report["transfer"]["examples"] != 28:
        raise ValueError("examples changed")
    times = report["timing"]
    for key, data in times["startup"].items():
        if microseconds(data["ns"], 1) != data["median_us"]:
            raise ValueError(key)
    for g, (name, rows) in zip(times["groups"], expected_groups().items(), strict=True):
        if g["name"] != name or g["rows"] != len(rows) or set(g["methods"]) != set(METHODS):
            raise ValueError("benchmark coverage changed")
        for r in g["methods"].values():
            if microseconds(r["batch_ns"], r["loops"] * len(rows)) != r["median_us"] or r[
                "exact"
            ] + r["gap"] + r["timeout"] != 7 * len(rows):
                raise ValueError("timing disagreement")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", type=Path)
    args = p.parse_args()
    saved = json.loads(RESULT.read_text())
    check(saved)
    if args.sources:
        with tempfile.TemporaryDirectory(dir=os.getenv("TMPDIR")) as temp:
            fresh = replay(args.sources.resolve(), Path(temp).resolve())
            if fresh != saved:
                raise ValueError("offline replay changed")
        print("Rebuilt both planners, reserve bounds, public examples and timing summaries.")
    print(
        sum(r["rows"] for r in saved["first"].values()),
        "orders,",
        saved["reserve"]["cases"],
        "budget checks,",
        saved["transfer"]["total"],
        "quotient tests and 35 timing cells.",
    )
