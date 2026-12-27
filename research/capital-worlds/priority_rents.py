"""The final disputed unit. Quotas, transfers and a costly fallback under complete information."""

import argparse
import json
from fractions import Fraction as Q
from pathlib import Path

from host_slots import DIR, GRAPH, bounds, expand, match

from data.evidence import read

OUT = DIR / "priority.json"
VALUES = (1, 2, 3, 5, 10, 20)
BALLOT = DIR / "host-slots.json"


def bargain(units, va, vb):
    """Two beneficiaries. Protocol chooses a split if both weakly accept, otherwise a contest."""
    if type(units) is not int or units < 0 or min(va, vb) <= 0:
        raise ValueError("Positive per-unit benefits and a nonnegative whole transfer")
    a = Q(va, va + vb)
    b = 1 - a
    x, y = units * va, units * vb
    effort_a = x * a * b
    effort_b = y * a * b
    floor_a, floor_b = x * a * a, y * b * b
    ok = []
    gap = None
    for n in range(units + 1):
        receipts = (n * va, (units - n) * vb)
        deficits = [floor_a - receipts[0], floor_b - receipts[1]]
        if max(deficits) <= 0:
            ok.append(n)
        if sum(deficits) <= 0:
            cost = max(0, *deficits)
            if gap is None or cost < gap:
                gap = cost
    if gap is None:
        raise ValueError("Even efficiency-maximizing agreement failed")
    if bool(ok) != (units == 0 or units * max(a, b) ** 2 + 1 <= units):
        raise ValueError("Quota characterization failed")
    return {
        "units": units,
        "values": [va, vb],
        "cost": str(effort_a + effort_b),
        "efforts": [str(effort_a), str(effort_b)],
        "fallback": [str(floor_a), str(floor_b)],
        "quotas": ok,
        "transfer": str(gap),
    }


def build(g):
    rows = expand(g)
    solo = read(BALLOT)["witnesses"]["tight"]["cut"]
    if len(solo) != 1:
        raise ValueError("The last binding set changed")
    key = solo[0]
    fixed = {k: sum(label == k and m == (key,) for label, m in rows) for k in ("C", "U")}
    residual = [(k, tuple(j for j in m if j != key)) for k, m in rows if m != (key,)]
    proof = match(residual, 10)
    if proof.total != len(residual) or fixed != {"C": 10, "U": 7}:
        raise ValueError("Separation failed")
    table = {}
    cert = {"block": [key, fixed["C"], fixed["U"], len(residual), 10, proof.total]}
    for slots in range(1, 18):
        t, bottom, h, m, n = bounds(rows, slots)
        d = h - bottom
        if d != n - m or d != h + n - t:
            raise ValueError("Check rights on the margin")
        if slots >= 10 and (t != 72 + slots or d != 17 - slots):
            raise ValueError("Tail decomposition")
        opts = {str(v): bargain(d, v, 1) for v in VALUES}
        table[str(slots)] = {
            "portfolio": [t, bottom, h, m, n, d],
            "terms": {k: [len(o["quotas"]), o["transfer"]] for k, o in opts.items()},
        }
        if slots in (2, 3, 10, 15, 16, 17):
            cert["c" + str(slots)] = [t, bottom, h, m, n, d]
    examples = {str(d) + "-" + str(v): bargain(d, v, 1) for d in (1, 2, 6) for v in (1, 3, 10)}
    return {"base": list(proof.choices), "path": table, "examples": examples, "certificates": cert}


def run():
    p = argparse.ArgumentParser(description=__doc__)
    args = p.add_mutually_exclusive_group(required=True)
    args.add_argument("--check", action="store_true")
    args.add_argument("--root", type=Path)
    args.add_argument("--build", action="store_true")
    a = p.parse_args()
    public = read(GRAPH)
    if a.root:
        from host_quotes import batch
        from host_slots import graph

        if graph(batch(a.root / "open-capital/work", "a")[0]) != public:
            raise ValueError("Eligibility changed")
    data = build(public)
    if a.build:
        OUT.write_text(json.dumps(data, indent=2) + "\n")
    elif read(OUT) != data:
        raise ValueError("Check rights or transfers")
    print("17 capacity levels, 102 quota problems and the independent schedule for 72 rows")


if __name__ == "__main__":
    run()
