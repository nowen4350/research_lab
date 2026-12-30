"""Exploratory sensitivity after the main timing run. Use the solver's own clock."""

import argparse
import json
import os
from pathlib import Path
from time import perf_counter_ns

import highspy
from sealed_market import linear, verify, workloads


def inspect(books, labels):
    solver = highspy.Highs()
    f = linear(len(books[0]), labels, solver=solver)
    for b in books:
        verify(b, f(b))
    rows = []
    for _ in range(7):
        before = solver.getRunTime()
        start = perf_counter_ns()
        outputs = [f(b) for b in books]
        wall = perf_counter_ns() - start
        inside = round((solver.getRunTime() - before) * 1e9)
        for b, y in zip(books, outputs, strict=True):
            verify(b, y)
        rows.append(dict(wall_ns=wall, inside_ns=inside))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    data = workloads()[128]
    with args.output.open("x") as out:
        json.dump({k: inspect(data, k == "labels") for k in ("lp", "labels")}, out, indent=2)
        out.write("\n")
