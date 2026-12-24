"""Integer witnesses for the sampled limits and exact one-week trade-offs."""

import argparse
import json
import math
from fractions import Fraction as F
from pathlib import Path

from job_queue import cycle
from queue_bounds import strongest
from queue_power import HERE, PREVIOUS, RATES, Q, check, hours, physical


def active(lines, low, high):
    """Max of affine functions b-mP on [low, high]. Return start point and (b,m)."""
    hull = []
    for b, m in sorted(lines, key=lambda row: (-row[1], row[0])):
        while hull:
            t, (a, k) = hull[-1]
            if k != m:
                x = (a - b) / (k - m)
                if x > t:
                    break
            hull.pop()
        hull.append((x if hull else F(low), (b, m)))
    return [(x, line) for x, line in hull if x < high]


def lower(witness, room):
    rhs = (witness["stop"] - witness["start"]) * Q - witness["generation_kwh"]
    k = witness["draws"]
    check(k > 0, "no draw in binding cut")
    return F(rhs - (0 if witness["loop"] else room), k), F(witness["rate_hours"], k)


def curve(trace, high, room):
    """Add valid lower bounds until each remaining vertex has a feasible schedule."""
    lines = {(F(0), F(0)): None}
    known = set()
    for _ in range(200):
        hull = active(lines, Q, high)
        for r, (b, m) in [*hull, (F(high), hull[-1][1])]:
            energy = b - m * r
            if (r, energy) in known:
                continue
            scale = math.lcm(r.denominator, energy.denominator)
            power = [x * scale for x in trace]
            rate = int(r * scale)
            cap = int(energy * scale)
            possible = cycle(power, Q * scale, cap, rate)
            if possible is not None and possible[0] <= room * scale:
                check(
                    physical(power, rate, cap, work=Q * scale) == possible[0], "different schedule"
                )
                known.add((r, energy))
                continue
            cut = strongest(power, Q * scale, rate, cap, room * scale)
            check(
                cut.pop("excess_kwh") > 0 and cut["generation_kwh"] % scale == 0,
                "no violated bound",
            )
            cut["generation_kwh"] //= scale
            key = lower(cut, room)
            check(key not in lines and key[0] - key[1] * r > energy, "bound did not improve")
            lines[key] = cut
            break
        else:
            return [
                dict(from_kw=str(x), storage_kwh=str(b - m * x), cut=lines[b, m])
                for x, (b, m) in hull
            ]
    raise ValueError("too many cuts")


def replay(root):
    raw = json.loads((HERE / "queue-results.json").read_text())
    old = hours.read(PREVIOUS / "hours.json")
    output, _, _, _ = hours.traces(root / "grid")
    gross = [sum(row) for row in zip(*output.values(), strict=True)]
    result = {}
    for name, data in raw["limits"].items():
        ceiling = old["scenarios"][name]["cap_kwh"]
        power = [ceiling - x for x in gross]
        counted = 0
        for rate, row in data["rates_mw"].items():
            for delay, cap in zip(raw["delays"], row["store_kwh"], strict=True):
                if cap:
                    w = strongest(power, Q, int(rate) * 1000, cap - 1, delay * Q)
                    check(w["excess_kwh"] > 0, "missing lower bound")
                    check(
                        math.ceil(
                            lower(w, delay * Q)[0] - lower(w, delay * Q)[1] * int(rate) * 1000
                        )
                        == cap,
                        "cap",
                    )
                    counted += 1
        result[name] = dict(one_less=counted, week=curve(power, max(RATES) * 1000, 168 * Q))
    return result


def verify_curve(result):
    raw = json.loads((HERE / "queue-results.json").read_text())
    old = hours.read(PREVIOUS / "hours.json")
    check(result.keys() == raw["limits"].keys(), "missing cases")
    total = 0
    for name, data in result.items():
        sample = raw["limits"][name]["rates_mw"]
        high = old["scenarios"][name]["cap_kwh"]
        needed = sum(cap > 0 for r in sample.values() for cap in r["store_kwh"])
        check(data["one_less"] == needed, "wrong number of lower bounds")
        points = data["week"]
        lines = {}
        for v in points:
            cut = v["cut"]
            length = cut["stop"] - cut["start"]
            rate = cut["rate_hours"]
            runs = cut["draws"]
            check(0 <= cut["start"] < cut["stop"] <= 8760, "interval")
            check(not cut["loop"] or length == 8760, "incomplete loop")
            check(0 <= rate < length and 0 < runs <= min(length - rate, rate + 1), "cut counts")
            check(0 <= cut["generation_kwh"] <= (length - rate) * high, "power above ceiling")
            b, m = lower(cut, 168 * Q)
            lines[b, m] = cut
            check(F(v["storage_kwh"]) == b - m * F(v["from_kw"]) >= 0, "line mismatch")
        expected = active(lines, Q, max(RATES) * 1000)
        check(
            expected == [(F(v["from_kw"]), lower(v["cut"], 168 * Q)) for v in points],
            "different frontier",
        )
        check(expected[-1][1][1] == 0, "final rate still binds")
        for rate, row in sample.items():
            energy = max(b - m * int(rate) * 1000 for b, m in lines)
            check(
                math.ceil(energy) == row["store_kwh"][raw["delays"].index(168)], "week disagreement"
            )
        total += len(points)
    print(f"{total} linear segments checked against both sets of seven one-week cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    view = json.loads((HERE / "week.json").read_text())
    verify_curve(view)
    if args.check:
        check(replay(args.check) == view, "different joint frontier")
        print("All positive integer optima have lower bounds and all vertices have schedules")
