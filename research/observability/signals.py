"""Path consistency, finite procurement losses and queue sensitivity."""

import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.append("research/company-evidence")
from balance import states

SHA = "916e2a10f3f98dc7b4bc4b9556c4bd1556b64e05afb39b4dd1fe81c8d37b78dd"


def paths(ratios):
    chain = math.prod(ratios[y, y + 1] for y in range(2021, 2025))
    direct = ratios[2021, 2025]
    return abs(chain - direct) * 100, (chain - 1) * (direct - 1) < 0


def lights(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("night light source changed")
    panel = defaultdict(dict)
    with path.open() as f:
        for row in csv.DictReader(f):
            group = panel[row["adcode"]]
            pair = int(row["base_year"]), int(row["cmp_year"])
            ratio = float(row["sum_ratio"])
            if pair in group or not 2021 <= pair[0] < pair[1] <= 2025 or not 0 < ratio < math.inf:
                raise ValueError("invalid pair")
            group[pair] = ratio
    if len(panel) != 34 or any(len(d) != 10 for d in panel.values()):
        raise ValueError("incomplete panel")
    gaps, flips = zip(*(paths(d) for d in panel.values()), strict=True)
    return dict(
        n=len(gaps),
        median_pp=round(statistics.median(gaps), 4),
        max_pp=round(max(gaps), 4),
        over_one=sum(g > 1 for g in gaps),
        flips=sum(flips),
    )


def loss(outputs):
    return min(sum(abs(q - y) for y in outputs) for q in range(11))


def risks(evidence):
    feasible = [s for s in states() if all(s[k] == v for k, v in evidence.items())]
    if not feasible:
        raise ValueError("inconsistent evidence")
    result = {}
    for k in (None, "emissions", "load", "other", "domestic", "stock"):
        by = defaultdict(list)
        for s in feasible:
            by[s.get(k)].append(s["output"])
        result[k or "prior"] = round(sum(loss(group) for group in by.values()) / len(feasible), 5)
    return dict(n=len(feasible), risk=result)


def queue(capacity, growth, spill):
    pending = waiting = 0.0
    arrivals = read = referred = completed = 0.0
    for t in range(1, 11):
        incoming = 1000 * (1 + growth) ** t
        arrivals += incoming
        pending += incoming
        done = min(capacity, pending)
        read += done
        pending -= done
        follow = 180 + spill * max(0, done - 1000)
        referred += follow
        waiting += follow
        served = min(190, waiting)
        completed += served
        waiting -= served
    if not math.isclose(arrivals, read + pending) or not math.isclose(
        referred, completed + waiting
    ):
        raise ValueError("unbalanced queues")
    return [round(pending, 2), round(waiting, 2)]


if __name__ == "__main__":
    trade = dict(imports=1, exports=6)
    out = dict(
        lights=lights(Path(sys.argv[1]) / "observe" / "lights.csv"),
        trade=risks(trade),
        with_emissions=risks(dict(trade, emissions=32)),
        queues=[
            dict(cap=cap, growth=g, spill=p, backlogs=queue(cap, g, p))
            for cap in (1000, 1300)
            for g in (0, 0.01, 0.03)
            for p in (0, 0.2)
        ],
    )
    print(json.dumps(out, indent=2))
