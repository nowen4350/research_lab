"""What does unlimited design time buy in one night of bench access?"""

import argparse
import json
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

from order_game import Contract, report
from world_kernel import Context, Kernel, point

from data.evidence import read

HERE = Path(__file__).parent
OUT = HERE / "overnight-results.json"
DEPTH = HERE / "overnight-depth.json"


def boards(policy, cycles=3, persist=F(1), tolerance=F(1, 4)):
    """The shift is hidden from the policy. A reset resamples it uniformly."""
    if cycles < 1 or not 0 <= persist <= 1 or tolerance < 0:
        raise ValueError("Invalid horizons, persistence or tolerance")

    def choose(who, reading):
        if who == "mean":
            return point(0)
        if who == "blind":
            return point(1)
        if who == "learn":
            return point(-reading if reading else 1)
        if who == "coupon":
            return point(-reading if reading else "test")
        raise ValueError(who)

    def run(c, x):
        ok = x != "test" and abs(x + c.shock) <= tolerance
        return point(int(ok))

    machine = Kernel(
        lambda c: point(c.state),
        choose,
        lambda _, x: point(x),
        run,
        lambda c, _x, _ok: point(c.shock),
    )
    # For "coupon" only, a reset before work would need another diagnostic.
    # Use this plan on a fixed batch. In other plans the first unit is itself a probe.
    prior = {Context(0, s, policy): F(1, 2) for s in (-1, 1)}
    yields = []
    for _ in range(cycles):
        hits = 0
        future = Counter()
        for event, w in machine.events(prior):
            hits += event.after * w
            future[Context(event.report, event.context.shock, policy)] += w * persist
            for s in (-1, 1):
                future[Context(0, s, policy)] += w * (1 - persist) / 2
        if sum(future.values()) != 1:
            raise ArithmeticError("Lost probability")
        prior = dict(future)
        yields.append(float(hits))
    return {"per_slot": yields, "mean": sum(yields)}


def lab_cases():
    base = Contract()
    return {
        "base": base,
        "buyer_declines_ties": replace(base, accept_tie=False),
        "reset_every_order": replace(base, persist=F(0)),
        "half_persist": replace(base, persist=F(1, 2)),
        "never_reset": replace(base, persist=F(1)),
        "no_downtime": replace(base, downtime=0),
        "cap_at_20": replace(base, prices=(10, 20)),
        "poor_service": replace(base, success=F(3, 5)),
    }


def compare(contract, horizon):
    return {
        mode: report(replace(contract, disclose=mode == "shared"), horizon)
        for mode in ("sealed", "shared")
    }


def scenario():
    plans = {name: boards(name) for name in ("mean", "blind", "coupon", "learn")}
    plans["fresh_lots"] = boards("learn", persist=F(0))
    plans["some_resets"] = boards("learn", persist=F(4, 5))
    plans["wide"] = boards("mean", tolerance=F(1))
    return {"three_slots": plans, "markets": {k: compare(c, 100) for k, c in lab_cases().items()}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, help="rebuild the hardware evidence")
    p.add_argument("--deep", action="store_true", help="recompute both 10,000-order trees")
    p.add_argument("--write", action="store_true", help="refresh the selected results after review")
    args = p.parse_args()
    if args.deep:
        if args.root:
            p.error("Run the two replays separately")
        result = compare(Contract(), 10000)
        path = DEPTH
        print(
            "Two 10,000-order games,",
            sum(r["nodes_per_layer"] * r["orders"] for r in result.values()),
            "node evaluations",
        )
    else:
        result = scenario()
        path = OUT
        if args.root:
            from overnight_evidence import replay

            result["robots"] = replay(args.root, read(HERE / "overnight-inputs.json"))
        elif args.write:
            p.error("Provide --root or --deep before writing")
        else:
            result["robots"] = read(path)["robots"]
        print("Seven bench cases, sixteen 100-order games.")
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n")
    if result != read(path):
        raise ValueError(f"Changed results in {path.name}")


if __name__ == "__main__":
    main()
