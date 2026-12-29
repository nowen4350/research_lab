"""Shipment/receipt compatibility under varying hypothetical transit times."""

from collections import defaultdict
from datetime import date

from soy_arrival import monthly
from soy_inputs import manifest, verify
from soy_routes import BR, US, max_flow, require, tonnes
from soy_shipping import CHINA, Load, bounds, dates, ledgers

DELAYS = ((0, 30), (0, 60), (0, 90), (0, 120), (15, 90))


def arrivals(panel, origin):
    """A missing cumulative report coarsens the next period, never implies zero."""
    batches = []
    for y in (2024, 2025, 2026):
        start, used = 1, 0
        for m in range(1, 13 if y < 2026 else 9):
            # May lacks its code footnote and the four fall US monthly cells are unavailable.
            if y == 2025 and (m == 5 or (origin == US and 9 <= m <= 11)):
                continue
            v = panel.get(100 * y + m, {}).get(origin)
            if v is None:
                continue
            require(v >= used, "Negative new receipts")
            batches.append(Load(*dates(y, start, m), CHINA, v - used))
            start, used = m + 1, v
        require(start == (13 if y < 2026 else 9), "Missing tail")
    return batches


def pair(left, right, lo, hi):
    """Match earliest feasible loads first, checking against an independent cut."""
    require(0 <= lo <= hi, "Delay window")
    for seq in (left, right):
        require(seq and all(r.first <= r.last and r.kg >= 0 for r in seq), "Bad interval")
        require(
            all(a.last < b.first for a, b in zip(seq, seq[1:], strict=False)), "Overlapping periods"
        )
    supply = [r.kg for r in left]
    demand = [r.kg for r in right]
    i = j = value = 0
    while i < len(left) and j < len(right):
        if supply[i] == 0 or (right[j].first - left[i].last).days > hi:
            i += 1
        elif demand[j] == 0 or (right[j].last - left[i].first).days < lo:
            j += 1
        else:
            q = min(supply[i], demand[j])
            value += q
            supply[i] -= q
            demand[j] -= q
    arcs = {("start", i): a.kg for i, a in enumerate(left, 1)}
    for j, b in enumerate(right, 1):
        arcs[-j, "end"] = b.kg
        for i, a in enumerate(left, 1):
            if (b.last - a.first).days >= lo and (b.first - a.last).days <= hi:
                arcs[i, -j] = min(a.kg, b.kg)
    require(value == max_flow(arcs, "start", "end"), "Queue and cut disagree")
    return value


def witness(ships, receipt, delay):
    """The largest single interval excess over even the union of all eligible loads."""
    best = (0, None, None, 0, 0)
    for i, b in enumerate(receipt):
        demand = 0
        for a in receipt[i:]:
            demand += a.kg
            supply = sum(
                q.kg for q in ships if q.first <= a.last and (b.first - q.last).days <= delay
            )
            if demand - supply > best[0]:
                best = (demand - supply, b.first, a.last, demand, supply)
    gap, begin, end, need, supply = best
    if gap:
        return [begin.isoformat(), end.isoformat(), tonnes(need), tonnes(supply), tonnes(gap)]
    return None


def audit(dispatch, receipt):
    """Full 2024-25 target bins on one side, unrestricted shoulders on the other."""

    def target(seq):
        return [r for r in seq if r.first.year >= 2024 and r.last.year <= 2025]

    dep, arr = target(dispatch), target(receipt)
    sent, landed = sum(r.kg for r in dep), sum(r.kg for r in arr)
    mismatch = {}
    for lo, hi in DELAYS:
        short = landed - pair(dispatch, arr, lo, hi)
        excess = sent - pair(dep, receipt, lo, hi)
        mismatch[f"{lo}-{hi}"] = [tonnes(short), tonnes(excess)]

    def shift(y, k):
        return dates(y - 1, 13 - k, 12 - k) if k else dates(y)

    shifts = {}
    for k in range(4):
        a, b = bounds(dispatch, shift(2024, k))
        c, d = bounds(dispatch, shift(2025, k))
        shifts[str(k)] = [tonnes(c[CHINA] - b[CHINA]), tonnes(d[CHINA] - a[CHINA])]
    received = defaultdict(int)
    for r in arr:
        received[r.last.year] += r.kg
    return {
        "target": [tonnes(landed), tonnes(sent)],
        "unmatched": mismatch,
        "witness_120": witness(dispatch, arr, 120),
        "arrival_change": tonnes(received[2025] - received[2024]),
        "shifted_change": shifts,
    }


def compute(folder):
    verify(folder, manifest("arrival"))
    panel, _, _ = monthly(folder)
    data, _ = ledgers(folder)
    out = {
        "unit": "tonnes. 2024-25 target, unmatched [receipts, departures] minimized separately. "
        "Delays in days. Fixed shifts in months, 2025 less 2024",
        "witness": ["first", "last", "receipts", "eligible supply", "deficit"],
    }
    for k, items in data.items():
        dep = sorted(
            r
            for r in items
            if r.buyer == CHINA
            and r.kg
            and date(2023, 8, 1) <= r.last
            and r.first <= date(2026, 5, 1)
        )
        out[k] = audit(dep, arrivals(panel, BR if k == "MDIC" else US))
    return out
