"""A replay of six gross output traces, with an optional ideal store. Integer kWh."""

import argparse
import csv
import hashlib
import sys
from calendar import monthrange
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
try:
    from data.evidence import anchors, archived, read
finally:
    sys.path.pop(0)

UNITS = {"CCT9": "47", "CCT10": "47", "CCT11": "47", "PCC5": "1378", "PCC6": "1378", "PCC7": "1378"}
START = datetime(2025, 1, 1)
N = 8760
LOADS = (100, 250, 500, 1000)


def require(test, msg):
    if not test:
        raise ValueError(msg)


def ideal(delta):
    """Return minimum kWh and a binding run (first index, duration), or no cycle.

    Starting with a full store, the running deficit resets when surplus overflows.
    With nonnegative net energy a worst run never needs more than one year. Scan
    twice to cover all intervals crossing the year boundary.
    """
    require(len(delta) > 0, "empty horizon")
    if sum(delta) < 0:
        return None
    high = debt = begin = first = length = 0
    for i, x in enumerate(delta * 2):
        debt = max(debt - x, 0)
        if debt > high:
            high, first, length = debt, begin % len(delta), i + 1 - begin
        if debt == 0:
            begin = i + 1
    require(length <= len(delta) and -sum((delta * 2)[first : first + length]) == high, "bad run")
    return high, first, length


def serve(delta, capacity):
    """Dispatch a lossless store greedily. Reuse the end level from the first cycle."""
    require(capacity >= 0 and delta, "invalid storage case")

    def cycle(level):
        hours = missed = 0
        for x in delta:
            level += x
            if level < 0:
                missed -= level
                hours += 1
            level = max(0, min(level, capacity))
        return level, hours, missed

    start = cycle(capacity if sum(delta) >= 0 else 0)[0]
    end, hours, missed = cycle(start)
    require(start == end, "nonrepeating store")
    return hours, missed


def traces(root):
    """Require a full fixed-CST year, including explicit zero operating times."""
    stamps = [(START + timedelta(hours=i)).strftime("%Y-%m-%dT%H") for i in range(N)]
    positions = dict(zip(stamps, range(N), strict=True))
    output = {k: [None] * N for k in UNITS}
    daily = Counter()
    partial = 0

    def rows(name):
        with (root / (name + ".csv")).open(newline="") as f:
            yield from csv.DictReader(f)

    for r in rows("units-hourly"):
        u, h = r["unit"], r["hour_cst"]
        if u not in UNITS or h[:4] != "2025":
            continue
        i = positions[h]
        require(r["plant"] == UNITS[u] and output[u][i] is None and r["op_time"], "unit hour")
        op = Decimal(r["op_time"])
        require(0 <= op <= 1 and (op == 0 or r["gross_mw"]), "missing output")
        kwh = op * Decimal(r["gross_mw"] or 0) * 1000
        require(kwh == int(kwh) >= 0, "kWh precision")
        partial += 0 < op < 1
        output[u][i] = int(kwh)
        daily[u, h[:10]] += int(kwh)
    require(all(None not in v for v in output.values()), "incomplete year")
    for r in rows("units-daily"):
        u, d = r["unit"], r["date"]
        if u in UNITS and d[:4] == "2025":
            require(r["plant"] == UNITS[u] and r["hours"], "unit day")
            require(daily.pop((u, d)) == Decimal(r["gross_mwh"] or 0) * 1000, "daily total")
    require(not daily, "missing day")
    load = {}
    for r in rows("area-hourly"):
        h = r["hour_cst"]
        if h[:4] == "2025":
            require(h not in load and r["demand"], "area hour")
            load[h] = int(r["demand"])
    require(set(load) == set(stamps), "incomplete demand")
    top = sorted(range(N), key=lambda i: (load[stamps[i]], i), reverse=True)[:100]
    return output, stamps, top, partial


def certificate(delta, top):
    """Sufficient monthly summaries. Direct interval search inside each month."""
    monthly = []
    start = 0
    for month in range(1, 13):
        end = start + 24 * monthrange(2025, month)[1]
        diffs = delta[start:end]
        net = list(accumulate(diffs, initial=0))
        monthly.append(
            dict(
                deficit=-net[-1],
                prefix=-min(net),
                suffix=max(net) - net[-1],
                inside=max(x - min(net[i:]) for i, x in enumerate(net)),
                short=sum(x < 0 for x in diffs),
                kwh_short=-sum(x for x in diffs if x < 0),
                peak=sum(delta[i] < 0 for i in top if start <= i < end),
            )
        )
        start = end
    return monthly


def from_months(months):
    """An interval either stays in one month or spans a boundary, including year-end."""
    if sum(m["deficit"] for m in months) > 0:
        return None
    largest = max(m["inside"] for m in months)
    for i, m in enumerate(months):
        gap = m["suffix"]
        for next_month in months[i + 1 :] + months[: i + 1]:
            largest = max(largest, gap + next_month["prefix"])
            gap += next_month["deficit"]
    return largest


def screen(spare, q, stamps, top):
    delta = [x - q * 1000 for x in spare]
    result = dict(
        months=certificate(delta, top),
        short_hours=sum(x < 0 for x in delta),
        peak_short_hours=sum(delta[i] < 0 for i in top),
        peak_shifted=[sum(delta[(i + offset) % N] < 0 for i in top) for offset in (-1, 1)],
        unserved_kwh=-sum(min(x, 0) for x in delta),
    )
    bound = ideal(delta)
    if bound is None:
        return result
    need, start, length = bound
    require(serve(delta, need) == (0, 0), "storage witness")
    if need:
        require(serve(delta, need - 1)[1] > 0, "nonbinding bound")
    h, e = serve(delta, 4 * q * 1000)
    result.update(
        required_kwh=need,
        first=stamps[start],
        length=length,
        last=stamps[(start + length - 1) % N],
        four_hour_short=h,
        four_hour_unserved_kwh=e,
    )
    return result


def replay(root):
    files = read(HERE / "grid-files.json")["extracts"]
    for name in ("units-hourly.csv", "area-hourly.csv", "units-daily.csv"):
        f = root / "grid" / name
        require(f.stat().st_size == files[name]["bytes"], name)
        require(hashlib.sha256(f.read_bytes()).hexdigest() == files[name]["sha256"], name)
    sources = read(HERE / "hours-files.json")
    require(set(sources) == {"epa", "eia"}, "hour definitions")
    for k, v in sources.items():
        anchors(archived(root / "hours", k, v), v)
    output, stamps, top, partial = traces(root / "grid")
    high = {u: max(v) for u, v in output.items()}
    gross = [sum(x) for x in zip(*output.values(), strict=True)]
    require(stamps[top[0]] == "2025-01-22T07" and gross[top[0]] == 806_000, "TVA peak")
    result = dict(unit_max_kwh=high, partial=partial, gross_kwh=sum(gross), scenarios={})
    # Compare an optimistic all-hour allowance to the fleet's highest simultaneous hour.
    for k, cap in [("individual", sum(high.values())), ("together", max(gross))]:
        spare = [cap - y for y in gross]
        result["scenarios"][k] = dict(
            cap_kwh=cap,
            spare_kwh=sum(spare),
            least_kwh=min(spare),
            first_minimum=stamps[spare.index(min(spare))],
            mw={str(q): screen(spare, q, stamps, top) for q in LOADS},
        )
    return result


def verify(result):
    require(set(result["unit_max_kwh"]) == set(UNITS) and result["partial"] == 1524, "scope")
    caps = sum(result["unit_max_kwh"].values())
    require(caps == 1_397_000 and result["gross_kwh"] == 1_956_049_800, "gross generation")
    primary = result["scenarios"]["individual"]
    secondary = result["scenarios"]["together"]
    require(
        primary["cap_kwh"] == caps and secondary["cap_kwh"] == caps - primary["least_kwh"],
        "ceilings",
    )
    for case in (primary, secondary):
        require(case["spare_kwh"] == case["cap_kwh"] * N - result["gross_kwh"], "energy balance")
        for q in LOADS:
            row = case["mw"][str(q)]
            months = row["months"]
            require(
                len(months) == 12 and from_months(months) == row["required_kwh"], "interval size"
            )
            require(sum(m["deficit"] for m in months) == N * q * 1000 - case["spare_kwh"], "year")
            for key, total in (
                ("peak", "peak_short_hours"),
                ("short", "short_hours"),
                ("kwh_short", "unserved_kwh"),
            ):
                require(sum(m[key] for m in months) == row[total], key)
            require(case["spare_kwh"] >= N * q * 1000, "annual deficit")
            require(0 < row["peak_short_hours"] <= min(row["short_hours"], 100), "counts")
            require(0 < row["four_hour_short"] <= row["short_hours"] <= N, "dispatch counts")
            require(0 < row["four_hour_unserved_kwh"] < row["unserved_kwh"], "energy short")
            span = datetime.fromisoformat(row["last"]) - datetime.fromisoformat(row["first"])
            require(row["length"] == int(span.total_seconds() / 3600) % N + 1, "witness duration")
            require(
                q * 4000
                < row["required_kwh"]
                <= min(row["unserved_kwh"], row["length"] * q * 1000),
                "bound",
            )
    for key, expected in {
        "short_hours": 2162,
        "peak_short_hours": 97,
        "required_kwh": 193_067_010,
        "four_hour_short": 1121,
        "length": 1156,
    }.items():
        require(primary["mw"]["1000"][key] == expected, key)


def check_originals(root, saved):
    """Cross-check the main result independently of all three extracts."""
    import duckdb

    manifest = read(HERE / "grid-files.json")["upstream"]
    inputs = {
        "area": [
            "EIA930_BALANCE_" + t + ".csv" for t in ("2025_Jan_Jun", "2025_Jul_Dec", "2026_Jan_Jun")
        ],
        "supply": ["emissions-hourly-2025-" + s + ".csv" for s in ("al", "ky")],
    }
    for names in inputs.values():
        for name in names:
            with (root / name).open("rb") as stream:
                require(
                    hashlib.file_digest(stream, "sha256").hexdigest() == manifest[name]["sha256"],
                    name,
                )
    limits = saved["scenarios"]["individual"]
    demand = limits["mw"]["1000"]
    expected = (
        N,
        limits["cap_kwh"],
        saved["gross_kwh"],
        demand["short_hours"],
        demand["peak_short_hours"],
        demand["required_kwh"],
        limits["least_kwh"],
        demand["unserved_kwh"],
    )
    paths = {k: [str(root / name) for name in names] for k, names in inputs.items()}
    with duckdb.connect(config={"threads": 3, "memory_limit": "2GB"}) as con:
        found = con.execute((HERE / "hours.sql").read_text(), paths).fetchall()
    require(found == [expected], f"Raw hourly comparison {found}")
    print("Direct SQL · five originals, eight quantities agree.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path, help="root holding grid/ and hours/")
    cli.add_argument("--verify-sources", type=Path, help="raw EPA and EIA files")
    args = cli.parse_args()
    saved = read(HERE / "hours.json")
    verify(saved)
    if args.verify_sources:
        check_originals(args.verify_sources, saved)
    if args.check:
        require(replay(args.check) == saved, "changed hourly result")
        print("52,560 unit hours match 2,190 fleet unit days and 8,760 area hours.")
    print("Six units, two limits, four flat loads. 1 GW · 2,162 short hours, 193.067 GWh ideal.")


if __name__ == "__main__":
    main()
