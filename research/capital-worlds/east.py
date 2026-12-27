"""Peak-constrained allocation and joint load witnesses for five reported maxima."""

from fractions import Fraction as Q

# One unit of demand is 100 kW, one unit of energy is 100 kWh.
N = 8784


def history(peaks, energy, residual):
    """Annual data in integer units. Construct exact divisible loads."""
    if len(peaks) != len(energy) or len(energy) != len(residual) or min(residual) < 0:
        raise ValueError("Invalid witness")
    count = N - 1 - len(peaks)
    if count <= 0:
        raise ValueError("Insufficient background hours")
    high = [p - v for p, v in zip(peaks, residual, strict=True)]
    others = [
        [p if i == j else Q(7 * p, 10) for i, p in enumerate(peaks)] for j in range(len(peaks))
    ]
    one = [high, *others]
    base = [
        Q(e - sum(values), count) for e, values in zip(energy, zip(*one, strict=True), strict=True)
    ]
    return [(1, row) for row in one] + [(count, base)]


def validate(peaks, energy, total, blocks):
    if sum(m for m, _ in blocks) != N or any(m <= 0 for m, _ in blocks):
        raise ValueError("Invalid horizon")
    if max(sum(row) for m, row in blocks) != total:
        raise ValueError("Coincident peak differs")
    for i, (p, e) in enumerate(zip(peaks, energy, strict=True)):
        if any(len(z) != len(peaks) or z[i] < 0 or p < z[i] for _, z in blocks):
            raise ValueError("Physical range error")
        if max(z[i] for _, z in blocks) != p:
            raise ValueError("Individual peak differs")
        if sum(m * z[i] for m, z in blocks) != e:
            raise ValueError("Energy differs")


def usable(p, row, install):
    return sum(min(h, v - z) for h, v, z in zip(install, p, row, strict=True))


def compare(source):
    peaks = [k * 100 for k in source["power_10MW"]]
    energy = [k * 1000000 for k in source["energy_100GWh"]]
    total = source["reported_east"][0] * 100
    gap = sum(peaks) - total
    n = len(peaks)
    prop = [p // 20 for p in peaks]
    equal = [sum(prop) // n] * n
    if gap <= 0 or gap > min(peaks) or sum(equal) != sum(prop) or any(p % 20 for p in peaks):
        raise ValueError("Need positive compatible gap and exact shares")
    rows = []
    for j in range(n + 1):
        r = [int(i == j) * gap for i in range(n)] if j < n else [Q(gap, n)] * n
        blocks = history(peaks, energy, r)
        validate(peaks, energy, total, blocks)
        values = []
        for design in (prop, equal, [gap] * n):
            minimum = min(usable(peaks, row, design) for _, row in blocks)
            if minimum.denominator != 1 or minimum != usable(peaks, blocks[0][1], design):
                raise ValueError("Need a tight integral first hour")
            values.append(int(minimum))
        rows.append(values)
    return {
        "unit": "100 kW",
        "province_total": sum(peaks),
        "region": total,
        "gap": gap,
        "budget": sum(prop),
        "install": [prop, equal],
        "firm": rows,
        "full_gap_cost": gap * n,
        "energy_gap_GWh": source["reported_east"][1] * 100 - sum(energy) // 10000,
        "dispatch_instead": sum(peaks[1:]) + source["jiangsu_dispatch_MW"] * 10,
    }
