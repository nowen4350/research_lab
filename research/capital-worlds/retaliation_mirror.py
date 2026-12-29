"""Measure destination-specific US export declines. No inference about China's other origins."""

import json
from collections import Counter
from decimal import Decimal

from retaliation_data import CN, HERE
from retaliation_inputs import LOCAL
from retaliation_mirror_plan import HK, WINDOWS, queries
from retaliation_observations import FLOW_DIR, document, outcome, parse, quantity
from retaliation_plan import MONTHS
from retaliation_score import mean, rate
from trade_signal_data import US

US_CATALOG = "https://comtradeapi.un.org/public/v1/getDa/C/M/HS?reportercode=842"
LEDGER = HERE / "retaliation-mirror-inputs.json"
PARTNERS = (0, CN, HK)


def manifest(root, pairs):
    return {
        "retrieved": "2026-12-29",
        "catalog": {"url": US_CATALOG, **document(root / LOCAL / "us-month.json", US_CATALOG)},
        "documents": {
            name: document(root / FLOW_DIR / name, url) for name, url, *_ in queries(pairs)
        },
    }


def read(root, pairs, ledger=None):
    if ledger is None:
        ledger = json.loads(LEDGER.read_bytes())
    if ledger != manifest(root, pairs):
        raise ValueError("US export evidence changed")
    catalog = json.loads((root / LOCAL / "us-month.json").read_bytes())
    releases = {}
    for r in catalog["data"]:
        m = r["period"]
        if m not in MONTHS:
            continue
        if (
            r["reporterCode"] != US
            or r["typeCode"] != "C"
            or r["freqCode"] != "M"
            or not r["isOriginalClassification"]
            or r["classificationCode"] != "H6"
            or not r["totalRecords"]
            or m in releases
        ):
            raise ValueError("Unexpected US catalog")
        releases[m] = [r["firstReleased"][:10], r["lastReleased"][:10]]
    if sorted(releases) != MONTHS:
        raise ValueError("Incomplete US catalog")
    observed = {}
    summary = {j: Counter() for j in PARTNERS}
    for name, _url, period, codes in queries(pairs):
        rows = parse(root / FLOW_DIR / name, US, period, codes, flow="X", partners=PARTNERS)
        for row in rows:
            partner = row["partnerCode"]
            k = period, row["cmdCode"], partner
            if k in observed:
                raise ValueError("Repeated US export")
            observed[k] = row
            c = summary[partner]
            c["rows"] += 1
            c["estimated_mass"] += int(row["isNetWgtEstimated"])
            c["missing_mass"] += int(not row["netWgt"])
            c["unestimated_alt_kg"] += int(bool(quantity(row, "alt")))
            c["reported"] += int(row["isReported"])
    return observed, {
        "partners": {str(k): dict(v) for k, v in summary.items()},
        "releases": {str(k): v for k, v in releases.items()},
    }


def totals(exports, k, year, months, mode):
    if (
        mode not in ("main", "alt", "plus_hk", "zero", "unestimated", "dollars")
        or not months
        or len(months) != len(set(months))
    ):
        raise ValueError("Unknown mode or window")
    value = world = china = Decimal(0)
    for m in months:
        parts = {}
        for j in PARTNERS if mode == "plus_hk" else (0, CN):
            r = exports.get((100 * year + m, k, j))
            if not r:
                if j == CN and mode == "zero" and year == 2025:
                    parts[j] = 0
                    continue
                return "missing_route"
            if j:
                value += r["primaryValue"]
            if mode == "dollars":
                parts[j] = Decimal(r["primaryValue"])
            else:
                q = quantity(r, mode if mode != "plus_hk" else "main")
                if not q:
                    return "missing_weight"
                parts[j] = q
        target = parts[CN] + parts.get(HK, 0)
        if parts[0] + 1 < target:
            return "inconsistent"
        china += target
        world += max(parts[0], target)
    return value, china, world


def event(exports, k, window, mode):
    months = WINDOWS[window]
    start = totals(exports, k, 2024, months, mode)
    if isinstance(start, str):
        return start
    value, a, w = start
    if value * 12 < len(months) * 100_000 or (mode != "dollars" and a * 12 < len(months) * 10_000):
        return "small"
    end = totals(exports, k, 2025, months, mode)
    if isinstance(end, str):
        return end
    _, b, z = end
    loss = 10 * b <= 7 * a
    outside = 10 * (z - b) <= 7 * (w - a) if w > a else None
    return {
        "loss": loss,
        "other_loss": outside,
        "isolated": loss and outside is False,
        "share_change": float(b / z - a / w),
    }


def contrast(values):
    summary = {"complete": len(values)}
    for name, i in (("target", 0), ("control", 1)):
        rows = [p[i] for p in values]
        summary[name] = {
            "loss": sum(x["loss"] for x in rows),
            "other_positive_base": sum(x["other_loss"] is not None for x in rows),
            "other_loss": sum(x["other_loss"] is True for x in rows),
            "isolated": sum(x["isolated"] for x in rows),
        }
    summary["loss_gap"] = rate(summary["target"]["loss"] - summary["control"]["loss"], len(values))
    summary["target_only"] = sum(a["loss"] and not b["loss"] for a, b in values)
    summary["control_only"] = sum(b["loss"] and not a["loss"] for a, b in values)
    summary["share_gap"] = mean([a["share_change"] - b["share_change"] for a, b in values])
    return summary


def compare(exports, pairs, mode, fixed=True):
    selected = {}
    varying = {}
    for name in WINDOWS:
        missing = Counter()
        sample = {}
        for pair in pairs:
            values = [event(exports, k, name, mode) for k in pair]
            if any(isinstance(v, str) for v in values):
                missing[
                    next(
                        v
                        for v in ("small", "missing_route", "missing_weight", "inconsistent")
                        if v in values
                    )
                ] += 1
            else:
                sample[tuple(pair)] = values
        selected[name] = sample
        varying[name] = {**contrast(sample.values()), "missing": dict(missing)}
    result = {"pairs": len(pairs), "varying": varying}
    if fixed:
        keep = sorted(set.intersection(*(set(s) for k, s in selected.items() if k != "year")))
        result["fixed"] = {
            k: contrast([s[p] for p in keep]) for k, s in selected.items() if k != "year"
        }
    return result


def agreement(exports, imports, pairs):
    """Include every nonmissing complete product at each side of the water."""
    stats = Counter()
    for k in sorted({k for p in pairs for k in p}):
        for year in (2024, 2025):
            r = imports.get((CN, year, k, US))
            stats["product_years"] += 1
            if not r:
                continue
            stats["cn_annual"] += 1
            for mode, field in (("main", "kg"), ("dollars", "usd")):
                x = totals(exports, k, year, WINDOWS["year"], mode)
                y = r["primaryValue"] if mode == "dollars" else quantity(r, mode)
                if isinstance(x, str) or not y:
                    continue
                stats[field + "_common"] += 1
                stats[field + "_within_10pct"] += int(abs(x[1] - y) * 10 <= y)
        a = event(exports, k, "year", "main")
        b = outcome(imports, CN, k, [2024], [2025])
        if isinstance(a, dict) and isinstance(b, dict):
            stats["common_event"] += 1
            stats["same_loss"] += int(a["loss"] == b["loss"])
            stats["export_loss"] += int(a["loss"])
            stats["import_loss"] += int(b["loss"])
    return dict(stats)


def report(root, pairs, imports, maps):
    exports, coverage = read(root, pairs)
    main = pairs["cn"]
    out = {"inputs": coverage, "agreement": agreement(exports, imports, main)}
    for mode in ("main", "dollars", "zero", "alt", "plus_hk", "unestimated"):
        out[mode] = compare(exports, main, mode, mode == "main")
    for date in ("feb", "mar"):
        out[date] = compare(exports, [p for p in main if maps[date][p[0]]["listed"]], "main", False)
    return out
