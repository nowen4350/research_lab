"""An observer chooses a cutoff after seeing the shipment decision.
Does a promise to deliver goods already underway restore gains?"""

import argparse
import json
from fractions import Fraction as Q

from transition import HERE, cases, dot, program, put, solve_tight, take

from data.evidence import read

OUT = HERE / "assurance.json"
PROOFS = HERE / "promises.json"


def experiments():
    for name in ("paid_delay", "cheap_delay", "spread_delay", "paid_aged", "aged_1", "aged_2"):
        for p in (Q(1, 2), Q(3, 5), Q(1)):
            yield name, (p, p), Q(1)
    for lag, name in enumerate(("one_period_shipping", "two_period_shipping"), start=1):
        for p in (Q(0), Q(2, 5), Q(41, 100), Q(42, 100), Q(43, 100), Q(1, 2), Q(1)):
            yield name, (p, p), Q(1)
        for p in (Q(1, 1000), Q(1, 100), Q(1, 20), Q(1, 10), Q(1, 4), Q(1, 2)):
            yield name, (Q(0), Q(0)), 1 - p
        threshold = Q(51, 50) ** (2 * lag) / 6
        for p in (threshold - Q(1, 1000), threshold, threshold + Q(1, 1000)):
            yield name, (p, Q(1)), Q(1)
            yield name, (Q(1), p), Q(1)


def schedules():
    table = read(HERE / "transition.json")["cases"]
    for name, (u, v), keep in experiments():
        spec = cases()[name]
        world, _, _, f, z, *_ = map(Q, table[name]["exact"])
        path = program(spec, floors=(f * keep, z * keep), insured=True, honor=(u, v))
        yield [name, str(u), str(v), str(keep)], path, world, f + z
    for name in (
        "one_period_shipping",
        "two_period_shipping",
        "M_loss",
        "H_loss",
        "equal",
        "equal_slow",
        "low_loss",
    ):
        spec = cases()[name]
        world, _, _, f, z, *_ = map(Q, table[name]["exact"])
        path = program(spec, world, floors=(f, z), insured=True, variable_floor=True)
        yield [name, "0", "0", "maximize floor"], path, world, f + z


def seek(label, obj):
    try:
        return obj.seek()
    except ValueError:
        if label[3] != "1":
            raise
    # Some nearly binding cutoffs made the floating solver report unknown
    # status. Borrow only an active set from a different guarantee. Recompute
    # all dual quantities on the actual matrix and reject any gap.
    spec = cases()[label[0]]
    row = read(HERE / "transition.json")["cases"][label[0]]["exact"]
    hint = program(spec, floors=tuple(map(Q, row[3:5])), insured=True, honor=(Q(3, 10), Q(3, 10)))
    x, prices = hint.seek()
    y = take(prices, len(hint.rows))
    tight = [j for j, col in enumerate(hint.cols) if dot(col, y) == hint.goal.get(j, 0)]
    new = solve_tight([(obj.cols[j], obj.goal.get(j, 0)) for j in tight], set(y))
    proof = [x, put(new)]
    obj.verify(proof)
    return proof


def assess(archive=None, renew=False):
    rows = []
    proofs = []
    for label, obj, world, isolated in schedules():
        if archive is not None and len(rows) >= len(archive):
            raise ValueError("Missing program")
        pair = seek(label, obj) if archive is None or renew else archive[len(rows)]
        value = obj.verify(pair)
        if renew and value != obj.verify(archive[len(rows)]):
            raise ValueError("Objective changed")
        cap = label[-1] == "maximize floor"
        if cap:
            if not 0 <= value <= 1:
                raise ValueError("Guarantee outside unit interval")
        elif not isolated <= value <= world:
            raise ValueError("Invalid secured output")
        rows.append(
            [
                *label,
                str(value),
                round(float(value), 9),
                None
                if cap or world == isolated
                else round(float((value - isolated) / (world - isolated)), 9),
            ]
        )
        proofs.append(pair)
    if not rows or (archive is not None and len(archive) != len(rows)):
        raise ValueError("Missing or surplus programs")
    return {
        "columns": [
            "path",
            "inbound F",
            "inbound U",
            "fraction secured",
            "objective",
            "rounded",
            "share of unrestricted gain",
        ],
        "checks": rows,
    }, proofs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--refresh", action="store_true")
    group.add_argument("--resolve", action="store_true")
    opt = parser.parse_args()
    result, w = assess(None if opt.refresh else read(PROOFS), opt.resolve)
    if opt.refresh:
        OUT.write_text(json.dumps(result, indent=2) + "\n")
        PROOFS.write_text(json.dumps(w, separators=(",", ":")) + "\n")
    elif read(OUT) != result:
        raise ValueError("Revisit delivery assurance")
    print(f"Verified {len(w)} interruption schedules")
