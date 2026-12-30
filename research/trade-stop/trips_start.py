"""Measure the delay for a fresh process, with already installed tools and warm disk caches."""

import json
import random
import subprocess
import sys
import time
from pathlib import Path

import trips


def main(work):
    row = next(trips.varied())
    one = work / "one.txt"
    one.write_bytes(trips.encode([row]))
    methods = {k: [work / k / "trips", one, "0"] for k in ("prefix", "blocks")}
    for k, fn in (("cp_sat", "cp"), ("highs", "Highs(False)"), ("highs_zero", "Highs(True)")):
        methods[k] = [
            sys.executable,
            "-c",
            f"from trips_bench import {fn.split('(')[0]};print({fn}({row!r}))",
        ]
    samples = {k: [] for k in methods}
    answers = {}
    rng = random.Random(90129)
    for j in range(8):
        for k in rng.sample(list(methods), len(methods)):
            start = time.perf_counter_ns()
            result = subprocess.check_output(methods[k], cwd=trips.HERE).decode().strip()
            dt = time.perf_counter_ns() - start
            if answers.setdefault(k, result) != result:
                raise ValueError(f"unstable answer for {k}")
            if j:
                samples[k].append(dt)
    record = dict(row=row, answers=answers, ns=samples)
    (work / "startup.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
