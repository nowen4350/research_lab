"""Independent exporter-side comparison for the precommitted beef groups."""

from collections import Counter
from decimal import Decimal

from retaliation_beef_plan import WINDOWS
from retaliation_data import CN
from retaliation_mirror_plan import HK
from retaliation_observations import quantity
from retaliation_score import rate
from trade_signal_data import US


def paired(data, i, k, intervals, mode, hong_kong=False):
    """Require every requested destination and month in both periods. No interpolation."""

    def measure(t, j):
        r = data.get((i, t, k, j))
        if r is not None:
            return Decimal(r["primaryValue"]) if mode == "usd" else quantity(r, mode)

    values = []
    for periods in intervals:
        cn = other = Decimal(0)
        for t in periods:
            world, q = measure(t, 0), measure(t, CN)
            hub = measure(t, HK) if hong_kong else 0
            if None in (world, q, hub) or q + hub > world + 1:
                return None
            cn += q + hub
            other += max(0, world - q - hub)
        values.extend((cn, other))
    return tuple(values)


def summarize(rows, money=False):
    """Describe gross redirection and the part arithmetically paired to losses elsewhere."""
    by = Counter()
    sources = set()
    for (i, _), (a, b, c, d) in rows.items():
        sources.add(i)
        by.update(
            dict(
                initial=a,
                final=c,
                other_initial=b,
                other_final=d,
                gross_up=max(0, c - a),
                gross_down=max(0, a - c),
                possible_shift=min(max(0, c - a), max(0, b - d)),
            )
        )
    report = {"routes": len(rows), "reporters": len(sources)}
    if rows:
        by.update(
            {
                "change": by["final"] - by["initial"],
                "elsewhere": by["other_final"] - by["other_initial"],
            }
        )
        report["usd" if money else "tonnes"] = {
            k: round(x) if money else round(float(x / 1000), 3) for k, x in by.items()
        }
        for key, total, base in (
            ("target_growth", "change", "initial"),
            ("other_growth", "elsewhere", "other_initial"),
            ("coincident", "possible_shift", "gross_up"),
        ):
            report[key] = rate(float(by[total]), float(by[base]))
    return report


def mirrors(data, rows, y):
    """Compare both accounts on the very same complete country-product pairs."""
    same = matched = close = 0
    tally = Counter()
    for (i, k), (a, _, c, _) in rows.items():
        before, after = (data.get((CN, t, k, i)) for t in (y, y + 1))
        if before is None or after is None:
            continue
        p, q = before["netWgt"], after["netWgt"]
        matched += 1
        same += int((a < c) == (p < q) and (a > c) == (p > q))
        close += int(10 * abs(p - a) <= p) + int(10 * abs(q - c) <= q)
        tally.update(
            dict(
                reported_by_china=q - p,
                reported_by_exporters=c - a,
                positive_import_changes=max(0, q - p),
                positive_export_changes=max(0, c - a),
            )
        )
    return {
        "common": matched,
        "same_direction": same,
        "levels_within_tenth": close,
        "tonnes": {k: round(float(x / 1000), 3) for k, x in tally.items()},
    }


def evaluate(data, codes, reporters, dates, mode, hong_kong=False, year=None):
    obs = {}
    for i in reporters:
        for k in codes:
            value = paired(data, i, k, dates, mode, hong_kong)
            if value is not None:
                obs[i, k] = value
    result = summarize(obs, mode == "usd")
    if year and not hong_kong and mode != "usd":
        result["mirror"] = mirrors(data, obs, year)
    return result


def exports(data, codes, reporters):
    output = {}
    sessions = [
        ("net", "main", False),
        ("direct", "unestimated", False),
        ("alternate", "alt", False),
        ("including_hk", "main", True),
        ("dollars", "usd", False),
    ]
    for group, ids in [("us", [US]), ("suppliers", reporters[1:])]:
        annual = {}
        for year in (2023, 2024):
            dates = ([year], [year + 1])
            annual[str(year + 1)] = {
                k: evaluate(data, codes, ids, dates, mode, hk, year) for k, mode, hk in sessions
            }
        output[group] = annual
    monthly = {}
    for name, months in {**WINDOWS, "year": range(1, 13)}.items():
        dates = tuple([100 * y + m for m in months] for y in (2024, 2025))
        monthly[name] = {
            k: evaluate(data, codes, [US], dates, mode, hk) for k, mode, hk in sessions
        }
    output["timing"] = monthly
    stable = {}
    for k, mode, hk in sessions:
        dates = tuple([100 * y + m for m in range(1, 13)] for y in (2024, 2025))
        keep = [s for s in codes if paired(data, US, s, dates, mode, hk) is not None]
        windows = {}
        for w, months in WINDOWS.items():
            overlap = tuple([100 * y + m for m in months] for y in (2024, 2025))
            windows[w] = evaluate(data, keep, [US], overlap, mode, hk)
        stable[k] = windows
    output["fixed_timing"] = stable
    return output
