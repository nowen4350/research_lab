"""Apply a fixed-capacity hourly promise to the next year's realized path."""

from window import unpack


def promise(c, rate, urgent, delay):
    if rate < 0 or not 0 <= urgent <= 100 or delay < 0 or not c or min(c) < 0:
        raise ValueError("Invalid service test")
    if rate * urgent % 100:
        raise ValueError("Need exact power units")
    floor = rate * urgent // 100
    limit = (rate - floor) * delay
    # Keep all work in this diagnostic queue including missed deadlines.
    # Individual misses are not additive. Each positive cut is sufficient
    # to refute admission of the entire stream.
    work = maximum = 0
    start = left = end = 0
    breaches = 0
    immediate = 0
    worst_power = min(c)
    for i, z in enumerate(c):
        if z < floor:
            immediate += 1
        work = max(0, work + rate - z)
        if work == 0:
            start = i + 1
        if work > maximum:
            maximum, left, end = work, start, i + 1
        if work > limit:
            breaches += 1
    if maximum != (end - left) * rate - sum(c[left:end]):
        raise ValueError("Invalid worst run")
    return [
        int(worst_power >= floor and maximum <= limit),
        immediate,
        breaches,
        work,
        maximum,
        limit,
        left,
        end,
        sum(c[left:end]),
        max(0, floor - worst_power),
    ]


def apply(record, calls, count):
    c, p = unpack(record), record["full"]
    if len(c) != count:
        raise ValueError("Wrong transfer interval")
    contracts = [promise(c, 100000 * rate, urgent, delay) for rate, urgent, delay, _ in calls[:-1]]
    return {
        "hours": count,
        "missing": record["uncertain_hours"],
        "total": sum(c),
        "full": p,
        "min": min(c),
        "when": c.index(min(c)),
        "short": sum(z < p for z in c),
        "contracts": contracts,
        "energy": int(100 * sum(c) >= calls[-1][2] * p * count),
    }


def choice(sample, calls):
    answers = [a[0] for a in sample["contracts"]] + [sample["energy"]]
    return [
        [row[3], answer, int(row[3] == answer)] for row, answer in zip(calls, answers, strict=True)
    ]


def sites(years, peaks):
    """Would uniform 150 MW increments have power throughout each stress interval?"""
    out = {}
    for y, start, width in ((2025, 4160, 34), (2026, 4353, 33)):
        rows = years[y]
        out[str(y)] = {}
        for k, v in rows.items():
            margins = [95 * peaks[k] - 100 * d for d, _, _ in v[start : start + width]]
            out[str(y)][k] = [min(margins), sum(m >= 15000 for m in margins)]
    return out


def repair(record, location):
    """Check pure and blended investments against all 8,016 realized hours.

    Each unit of extra processing can add at most one unit per hour.
    Backup cannot add service above existing hardware plus new processors.
    """
    c = unpack(record)
    rate, delay = 2400000, 4
    first, last = 4353, 4386
    target = (last - first - delay) * rate
    gap = target - sum(c[first:last])
    full = record["full"]
    partial = sum(z < full for z in c[first:last])
    length = last - first
    if gap <= 0 or not partial:
        raise ValueError("Invalid stress window")
    available = [k for k, (m, _) in location.items() if length * m >= gap]
    if not available:
        raise ValueError("No site could support the equipment")
    # Use extra machines only while there is verified electrical room.
    # No benefit outside the stress window is needed for this witness.
    for i in range(11):
        scale = 10 * partial * length
        x = gap * i * partial
        y = gap * (10 - i) * length
        delivered = [
            min(z * scale + y, full * scale) + x if first <= j < last else z * scale
            for j, z in enumerate(c)
        ]
        if (
            not promise(delivered, rate * scale, 0, delay)[0]
            or sum(delivered[first:last]) != target * scale
        ):
            raise ValueError("Window did not support the complete schedule")
    if not promise(c, rate, 0, 5)[0]:
        raise ValueError("Extra delay insufficient")
    # A causal policy with ideal pooled backup, no power limit. Use at the
    # latest possible hour. A single interval proves minimal total energy.
    backlog = 0
    high = []
    for hour, z in enumerate(c):
        backlog = max(0, backlog + rate - z)
        if backlog > delay * rate:
            amount = backlog - delay * rate
            if amount > full - z:
                raise ValueError("Backup exceeded the hardware limit")
            high.append([hour, amount])
            backlog -= amount
    if sum(x for _, x in high) != gap or backlog != 0:
        raise ValueError("Need extra energy beyond the lower bound")
    return {
        "eligible": available,
        "gap": gap,
        "useful_hours": [length, partial],
        "last_minute": high,
        "added_fraction": list(range(0, 101, 10)),
    }
