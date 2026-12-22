"""Hourly energy matching with an explicit backstop. All units are GW or GWh."""

import argparse
import math
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
from ledger import HERE, archive, read, report

YEARS = (2023, 2024, 2025)
EFFICIENCY = 0.85


def profiles(root):
    paths = [
        str(archive(root, n, manifest))
        for manifest in ("prior-hourly-files.json", "hourly-files.json")
        for n in read(manifest)
    ]
    with duckdb.connect(config={"threads": 3, "memory_limit": "2GiB", "temp_directory": ""}) as db:
        rows = db.execute((HERE / "hours.sql").read_text(), [paths]).fetchall()
    series = defaultdict(list)
    for area, ending, count, ids, ns, nw, sun, wind in rows:
        target = datetime(YEARS[0], 1, 1, 9) + timedelta(hours=len(series[area]))
        if ending != target or count != ids:
            raise ValueError(f"Gap or duplicate in {area} at {ending}")
        series[area].append((count, ns, nw, sun, wind))
    if (
        not {"pooled", "TEX", "MIDA", "CAL"} <= set(series)
        or len(series) != 14
        or any(
            len(t) != 24 * (datetime(YEARS[-1] + 1, 1, 1) - datetime(YEARS[0], 1, 1)).days
            for t in series.values()
        )
    ):
        raise ValueError("Incomplete year or region")
    return series


def normalize(values):
    """Treat reported net draw at night as zero available output after regional aggregation."""
    if not values or not all(map(math.isfinite, values)):
        raise ValueError("Invalid generation profile")
    usable = [max(0, x) for x in values]
    avg = math.fsum(usable) / len(usable)
    if avg <= 0:
        raise ValueError("No generation")
    return [x / avg for x in usable]


def ideal_capacity(supply):
    """Range of cumulative deviations. Exact for cyclic lossless storage at annual parity."""
    if (
        not supply
        or any(not math.isfinite(x) or x < 0 for x in supply)
        or abs(math.fsum(supply) - len(supply)) > 1e-7
    ):
        raise ValueError("Requires exact annual energy matching")
    level = low = high = 0.0
    for x in supply:
        level += x - 1
        low = min(low, level)
        high = max(high, level)
    return high - low


def dispatch(supply, hours, efficiency=EFFICIENCY, power=1.0):
    """1 GW constant demand. Charge from surplus only. Stock is deliverable GWh."""
    if (
        not supply
        or not math.isfinite(hours + power)
        or hours < 0
        or not 0 < efficiency <= 1
        or power <= 0
        or any(x < 0 or not math.isfinite(x) for x in supply)
    ):
        raise ValueError("Infeasible parameters")

    def year(opening):
        stock = opening
        backup = curtailed = loss = peak = 0.0
        gaps = 0
        for x in supply:
            if x >= 1:
                take = min(x - 1, power, (hours - stock) / efficiency)
                stock = min(hours, stock + take * efficiency)
                curtailed += x - 1 - take
                loss += take * (1 - efficiency)
            else:
                delivered = min(stock, 1 - x, power)
                stock -= delivered
                unmet = 1 - x - delivered
                backup += unmet
                peak = max(peak, unmet)
                gaps += int(unmet > 1e-9)
        return stock, backup, peak, gaps, curtailed, loss

    # Each hour clips a translation into [0, hours]. The annual map is another
    # clipped translation. Apply it to the endpoint in the direction of net flow.
    net = math.fsum(min(x - 1, power) * efficiency if x > 1 else max(x - 1, -power) for x in supply)
    opening = year(hours if net >= 0 else 0.0)[0]
    closing, backup, peak, gaps, waste, loss = year(opening)
    if abs(closing - opening) > 1e-6:
        raise ArithmeticError("Storage supplied unaccounted opening energy")
    if abs(math.fsum(supply) + backup - len(supply) - waste - loss) > 1e-6:
        raise ArithmeticError("Annual energy does not balance")
    return dict(
        backup_gwh=round(backup, 4),
        backup_pct=round(100 * backup / len(supply), 4),
        peak_backup_gw=round(peak, 5),
        hours_needing_backup=gaps,
        curtailed_gwh=round(waste, 4),
        loss_gwh=round(loss, 4),
    )


def shifted_backup(supply, flex, spare, window=24):
    """Minimum backup GWh if all divisible work is available at each window's start.

    Normalize to 1 GWh of useful service each hour on average. No storage. Serve the
    rigid load first, then allocate batch work to spare generation up to the IT cap.
    All remaining work can use backup because total throughput is at least demand.
    """
    if (
        not supply
        or not 0 <= flex <= 1
        or not math.isfinite(spare)
        or spare < 0
        or window < 1
        or len(supply) % window
        or any(x < 0 or not math.isfinite(x) for x in supply)
    ):
        raise ValueError("Invalid window or load")
    base = 1 - flex
    total = 0.0
    for start in range(0, len(supply), window):
        block = supply[start : start + window]
        rigid = math.fsum(max(0, base - x) for x in block)
        batch = math.fsum(min(spare + flex, max(0, x - base)) for x in block)
        total += rigid + max(0, flex * window - batch)
    return total


def summarize(data):
    entries, n_sun, n_wind, sun, wind = zip(*data, strict=True)
    if None in sun or None in wind:
        raise ValueError("No reported standalone solar or wind for at least one hour")
    solar, windpower = map(normalize, (sun, wind))
    base = [0.5 * x + 0.5 * y for x, y in zip(solar, windpower, strict=True)]
    scenarios = {}
    for extra in (1, 1.25, 1.5):
        curve = [x * extra for x in base]
        scenarios[str(extra)] = {str(h): dispatch(curve, h) for h in (0, 4, 12, 24, 72, 168)}
    return {
        "hours": len(data),
        "entries": sum(entries),
        "solar_observed": sum(n_sun),
        "wind_observed": sum(n_wind),
        "adjusted_gwh": {
            "solar": round(math.fsum(sun) / 1000, 3),
            "wind": round(math.fsum(wind) / 1000, 3),
        },
        "clipped_gwh": {
            "solar": round(sum(-x for x in sun if x < 0) / 1000, 3),
            "wind": round(sum(-x for x in wind if x < 0) / 1000, 3),
        },
        "ideal_energy_gwh": round(ideal_capacity(base), 3),
        "cases": scenarios,
        "mix_check": {
            str(p): dispatch(
                [p * x + (1 - p) * y for x, y in zip(solar, windpower, strict=True)], 4
            )
            for p in (0, 0.25, 0.75, 1)
        },
    }


def fill(values):
    """Same UTC hour on adjacent days for sporadic region-wide reporting gaps."""
    if all(x is None for x in values):
        return [0.0] * len(values)
    fixed = list(values)
    for i, x in enumerate(values):
        if x is not None:
            continue
        nearby = [
            values[j] for j in (i - 24, i + 24) if 0 <= j < len(values) and values[j] is not None
        ]
        if not nearby:
            raise ValueError("Cannot fill an extended gap")
        fixed[i] = math.fsum(nearby) / len(nearby)
    return fixed


def pool(series):
    corrections = [[0.0, 0.0] for _ in series["pooled"]]
    out = {}
    audit = {}
    for area, rows in series.items():
        if area == "pooled":
            continue
        sun, wind = zip(*[r[3:] for r in rows], strict=True)
        audit[area] = [sun.count(None), wind.count(None)]
        complete = []
        for i, (s, w) in enumerate(zip(fill(sun), fill(wind), strict=True)):
            r = rows[i]
            if r[3] is None:
                corrections[i][0] += s
            if r[4] is None:
                corrections[i][1] += w
            complete.append((*r[:3], s, w))
        if area in ("TEX", "MIDA", "CAL"):
            out[area] = complete
    out["pooled"] = [
        (*r[:3], r[3] + ds, r[4] + dw)
        for r, (ds, dw) in zip(series["pooled"], corrections, strict=True)
    ]
    return out, audit


def compare(observed):
    fixed, audit = pool(observed)
    areas = {}
    for area, rows in fixed.items():
        result = summarize(rows)
        # Same 50/50 annual energy. Move load within a day, exclude storage.
        sun, wind = (normalize([r[i] for r in rows]) for i in (3, 4))
        base = [(s + w) / 2 for s, w in zip(sun, wind, strict=True)]
        result["shifted_backup_pct"] = {
            str(share): round(100 * shifted_backup(base, share, share) / len(base), 4)
            for share in (0.1, 0.25, 0.5)
        }
        raw = [(*r[:3], r[3] or 0.0, r[4] or 0.0) for r in observed[area]]
        result["zero_fill_4h"] = summarize(raw)["cases"]["1"]["4"]
        areas[area] = result
    return {"missing_region_hours_solar_wind": audit, "regions": areas}


def run(root):
    seen = profiles(root)
    start = 0
    out = {}
    for y in YEARS:
        end = start + 24 * (datetime(y + 1, 1, 1) - datetime(y, 1, 1)).days
        rows = compare({k: v[start:end] for k, v in seen.items()})
        if y != 2025:
            for result in rows["regions"].values():
                result.pop("mix_check")
                result["cases"] = {
                    extra: {h: result["cases"][extra][h] for h in hs}
                    for extra, hs in [("1", ("0", "4", "24")), ("1.5", ("24",))]
                }
        out[str(y)] = rows
        start = end
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    report(run(args.root), "hourly-results.json", args.show)
