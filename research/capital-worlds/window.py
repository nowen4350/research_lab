"""Exact mixed hourly service bounds with a tight window or point as witness."""

import argparse
from fractions import Fraction as Q
from itertools import groupby
from pathlib import Path

from data.evidence import read

HERE = Path(__file__).resolve().parent
CYCLES = HERE / "power-cycles.json"
RESULTS = HERE / "window.json"
DELAYS = (0, 1, 2, 4, 6, 8, 12, 24, 48, 168)
URGENT = (0, 10, 25, 50, 75, 100)


def rate_limit(capacity, delay, urgent):
    """One common rate in units per hour, with a fraction required immediately.

    A solution returns two independent witnesses. The upper witness is a cut
    (cycle, immediate point, or cyclic interval) binding at that exact rate.
    The lower witness is the backlog at the first boundary of a feasible loop.
    """
    if not capacity or min(capacity) < 0 or not 0 <= urgent <= 100 or delay < 0:
        raise ValueError("Invalid capacity or promise")
    n = len(capacity)
    free = Q(delay * (100 - urgent), 100)
    rate = Q(sum(capacity), n)
    witness = ["cycle", 0, n, sum(capacity)]
    least = min(capacity)
    if urgent and least * 100 < rate * urgent:
        rate = Q(least * 100, urgent)
        witness = ["point", capacity.index(least), 1, least]
    # At or below the mean, a worst deficit fits in at most one
    # cycle. The shortest maximizing interval avoids a spurious wrap.
    while True:
        u, v = rate.as_integer_ratio()
        start = carry = worst = opening = 0
        left = width = 0
        for i in range(2 * n):
            carry += u - capacity[i % n] * v
            if carry <= 0:
                carry = 0
                start = i + 1
            if carry > worst:
                worst, left, width = carry, start % n, i + 1 - start
            if i == n - 1:
                opening = carry
        if carry != opening or width > n:
            raise ValueError("The cycle did not close")
        if worst <= free * u:
            return [u, v, opening, worst, *witness]
        total = (width * u - worst) // v
        new = total / (width - free)
        if not 0 <= new < rate:
            raise ValueError("Window bound failed to tighten")
        rate = new
        witness = ["window", left, width, total]


def verify(capacity, delay, urgent, answer):
    """Check the complete path and the upper witness without searching for one."""
    u, v, at_start, high, kind, i, width, amount = answer
    n = len(capacity)
    if not n or not (0 <= i < n and 0 < width <= n) or min(capacity) < 0:
        raise ValueError("Invalid window")
    if not (0 <= urgent <= 100 and delay >= 0 and v > 0 and u >= 0 and at_start >= 0):
        raise ValueError("Invalid contract")
    work = at_start
    maximum = at_start
    for g in capacity:
        if 100 * g * v < u * urgent:
            raise ValueError("Immediate service is impossible")
        work = max(0, work + u - g * v)
        maximum = max(maximum, work)
    if work != at_start or maximum != high or 100 * high > delay * (100 - urgent) * u:
        raise ValueError("Unattainable queue")
    if amount != sum((capacity + capacity)[i : i + width]):
        raise ValueError("Wrong interval amount")
    if kind == "cycle" and width == n:
        coefficient = width * 100
    elif kind == "point" and width == 1:
        coefficient = urgent
    elif kind == "window":
        coefficient = width * 100 - delay * (100 - urgent)
    else:
        raise ValueError("Invalid cut")
    if coefficient <= 0 or coefficient * u != 100 * v * amount:
        raise ValueError("No tight upper bound")


def solve(capacity, delay, urgent):
    ans = rate_limit(capacity, delay, urgent)
    verify(capacity, delay, urgent, ans)
    return ans


def pack(series):
    return [[sum(1 for _ in group), v] for v, group in groupby(series)]


def unpack(record):
    runs = record["supply"]
    if not runs or any(m <= 0 or x < 0 or x > record["full"] for m, x in runs):
        raise ValueError("Out of range")
    return [x for m, x in runs for _ in range(m)]


def backup(capacity, full, percent):
    """Power and energy at zero delay for a fraction of installed capacity."""
    gaps = [max(0, full * percent - x * 100) for x in capacity]
    # Gaps in hundredths of the power unit.
    return [percent, max(gaps), sum(gaps), sum(v > 0 for v in gaps)]


def simulate(cycles):
    data = {}
    cert = {}
    for year, record in cycles.items():
        c, p = unpack(record), record["full"]
        hours = len(c)
        if hours != (8784 if year == "2024" else 8760) or pack(c) != record["supply"]:
            raise ValueError("Wrong year or noncanonical compression")
        a = {str(d): {str(s): solve(c, d, s) for s in URGENT} for d in DELAYS}
        b = [backup(c, p, pct) for pct in (50, 75, 90, 95, 99, 100)]
        total = sum(c)
        data[year] = {
            "full": p,
            "uncertain_hours": record["uncertain_hours"],
            "sum": total,
            "minimum": min(c),
            "below": b[-1][-1],
            "local": record["local"],
            "orders": a,
            "backup": b,
        }
        cert["physical" + year] = [hours, p, total, min(c), record["local"], b[-1][-1]]
        cert["deadline" + year] = [
            x
            for delay in (0, 1, 4, 8, 24)
            for share in (0, 50)
            for x in a[str(delay)][str(share)][:2]
        ]
        cert["emergency" + year] = [x for row in b for x in row]
    return {
        "unit": "10 kW in a slot, 10 kWh per hour, backup in 100 W and 100 Wh",
        "order_key": "maximum extra hours, then percent immediate",
        "fields": [
            "numerator",
            "denominator",
            "opening scaled",
            "max scaled",
            "cut",
            "start",
            "duration",
            "supply",
        ],
        "backup_fields": ["percent", "power", "energy", "hours"],
        "years": data,
        "certificates": cert,
    }


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    mode.add_argument("--build", action="store_true")
    args = p.parse_args()
    if args.root:
        from power import rebuild

        cycles = rebuild(args.root)[1]
        if cycles != read(CYCLES):
            raise ValueError("Hourly cycles changed")
    else:
        cycles = read(CYCLES)
    out = simulate(cycles)
    if args.build:
        import json

        RESULTS.write_text(json.dumps(out, indent=2) + "\n")
    elif out != read(RESULTS):
        raise ValueError("Service frontier changed")
    print(f"Verified {len(cycles) * len(DELAYS) * len(URGENT)} schedules and tight upper bounds")


if __name__ == "__main__":
    main()
