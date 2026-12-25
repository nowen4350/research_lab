# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["numpy>=2.2,<3","scipy>=1.15,<2","duckdb==2.0.1"]
# ///

"""Replay the macro envelopes with pinned solvers. See economy.md for the assumptions."""

import argparse
import json
import os
import sys
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"


def report(*args):
    print(*args, file=sys.stderr, flush=True)


def run(root, *, local=False):
    from certificates import certificates, order_bounds
    from compatibility import grid
    from figaro import read
    from mobilize import local_choices
    from multilateral import joint
    from origin_trace import demand_trace
    from timing import schedules
    from waves import cases

    results = {}
    for year, net in read(root / "io.tsv.gz", [2022, 2023, 2024]):
        report("matrix", year)
        audit = net.audit()
        if audit["balance_error_max_million"] or (net.use.sum(axis=1)[~net.active] > 0).any():
            raise ValueError("Unbalanced matrix or inputs without output")
        results[str(year)] = {
            "audit": audit,
            "local": local_choices(net),
            "tracing": demand_trace(net, ["CN", "US"], ["US", "CN"]),
            "compatibility": grid(net),
            "certified_ppb": certificates(net),
        }
        if year == 2024:
            results["order_bounds"] = order_bounds(net, results["2024"]["local"])
            results["timing"] = schedules(net)
            results["waves"] = cases(net)
            if not local:
                results["world"] = joint(net, log=report)
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    arg = p.add_mutually_exclusive_group(required=True)
    arg.add_argument("--examples", action="store_true")
    arg.add_argument("--data", type=Path, help="directory with the pinned input")
    p.add_argument("--local", action="store_true", help="skip the joint optimization")
    p.add_argument("--write", action="store_true", help="print JSON instead of checking it")
    a = p.parse_args()
    if a.examples:
        from examples_market import check

        check()
        return
    observed = run(a.data, local=a.local)
    text = json.dumps(observed, sort_keys=True, indent=2, allow_nan=False)
    if a.write:
        print(text)
        return
    expected = json.loads(Path(__file__).with_name("market.json").read_bytes())
    if a.local:
        del expected["world"]
    if json.loads(text) != expected:
        raise SystemExit("Market mismatch. Rebuild with --write and compare.")
    print(
        "FIGARO 2022-24, 50 areas by 64 sectors, three domestic comparisons per year, "
        "20 order bounds, "
        + (
            "timing and waves matched"
            if a.local
            else "timing, waves and 19 joint allocations matched"
        )
    )


if __name__ == "__main__":
    main()
