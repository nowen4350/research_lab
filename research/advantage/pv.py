"""Separate annual rated output (MW), end-year rates (MW/y) and US import flows (W)."""

import json
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path
from zipfile import ZipFile

from research.reallocation.trade_tape import member, tables

FIELDS = ("GEN_QY1_YR", "GEN_QY2_YR", "CON_QY1_YR", "CON_QY2_YR")
STAGES = {"cells": b"854142", "modules": b"854143"}
CODES = {p + suffix for p in STAGES.values() for suffix in (b"0010", b"0080")}


def border(path: Path, year: int, month: int = 12):
    expected = f"{year}{month:02}".encode()
    with ZipFile(path) as z:
        names = {
            r[:4]: r[11:].strip().decode("ascii")
            for r in z.read(member(z, "COUNTRY.TXT")).splitlines()
        }
        if (names[b"5700"], names[b"5600"], names[b"5530"]) != ("CHINA", "INDONESIA", "LAOS"):
            raise ValueError("mainland code")
        s, t, length = tables(z, "IMP_COMM")
        checks = {}
        with z.open(t) as f:
            for r in f:
                c = r[s["COMMODITY"]]
                if c[:6] not in STAGES.values():
                    continue
                if (
                    len(r) != length + 2
                    or r[s["UNIT_QY1"]].strip() != b"NO"
                    or r[s["UNIT_QY2"]].strip() != b"W"
                    or r[s["YEAR"]] + r[s["MONTH"]] != expected
                    or c in checks
                ):
                    raise ValueError("commodity, time or unit")
                checks[c] = [int(r[s[k]]) for k in FIELDS]
        if set(checks) != CODES:
            raise ValueError("check changing codes")
        m, t, length = tables(z, "IMP_DETL")
        totals = defaultdict(lambda: defaultdict(lambda: [0] * 4))
        shipping = defaultdict(Counter)
        scanned = selected = 0
        with z.open(t) as f:
            for r in f:
                scanned += 1
                if len(r) != length + 2 or not r.endswith(b"\r\n"):
                    raise ValueError("partial detail")
                c = r[m["COMMODITY"]]
                if c[:6] not in STAGES.values():
                    continue
                country = r[m["CTY_CODE"]]
                if (
                    c not in CODES
                    or country not in names
                    or r[m["YEAR"]] + r[m["MONTH"]] != expected
                ):
                    raise ValueError("country or period")
                selected += 1
                if country in (b"5600", b"5530") and c.startswith(STAGES["modules"]):
                    units, watt = int(r[m[FIELDS[0]]]), int(r[m[FIELDS[1]]])
                    shipping[names[country]].update(
                        units=units,
                        watts=watt,
                        consumed=int(r[m[FIELDS[3]]]),
                        customs=int(r[m["GEN_VAL_YR"]]),
                        vessel_kg=int(r[m["VES_WGT_YR"]]),
                        air_kg=int(r[m["AIR_WGT_YR"]]),
                        over_1000=watt if watt > 1000 * units else 0,
                    )
                row = totals[c][country]
                for i, k in enumerate(FIELDS):
                    row[i] += int(r[m[k]])
        if scanned * (length + 2) != t.file_size or not selected:
            raise ValueError("detail coverage")
    for c, target in checks.items():
        if [sum(x) for x in zip(*totals[c].values(), strict=True)] != target:
            raise ValueError("origin sum mismatch")
    result = {
        "arrivals": dict(shipping),
        "scanned": scanned,
        "relevant": selected,
        "reconciled": {k.decode(): checks[k] for k in sorted(checks)},
    }
    for stage, prefix in STAGES.items():
        watts = Counter()
        for c, data in totals.items():
            if c.startswith(prefix):
                for country, (_, w, _, _) in data.items():
                    watts[country] += w
        if any(w < 0 for w in watts.values()):
            raise ValueError("negative annual watts")
        result[stage] = {
            "general_w": watts.total(),
            "china_w": watts[b"5700"],
            "consumption_w": sum(v[3] for c, v in checks.items() if c.startswith(prefix)),
            "top_three_w": {names[n]: w for n, w in watts.most_common(3)},
        }
    return result


def flow(wafer: int, cell: int, module: int, bypass: int) -> int:
    """Largest one-year matched run at fixed envelopes and interchangeable watt-equivalents."""
    if min(wafer, cell, module, bypass) < 0:
        raise ValueError("negative flow")
    return min(module, cell, wafer + bypass)


def envelope(record: dict) -> dict:
    wafer, cell, module = other = [
        a - b for a, b in zip(record["world"], record["mainland"], strict=True)
    ]
    if min(other) <= 0:
        raise ValueError("stage residual")
    # Hypothetically dedicate 2% of global module production to bypassing wafers
    # outside China. These still count against TOTAL cells and modules. Floor MW.
    bypass = record["world"][2] * 2 // 100
    out = flow(*other, bypass)
    return {
        "outside_mw": other,
        "bypass_mw": bypass,
        "cell_gap_mw": module - cell,
        "cell_gap_pct": round(100 * float(Q(module - cell, module)), 4),
        "matched_mw": out,
        "gap_mw": module - out,
        "each_stage_doubled_mw": [
            flow(*(x * (1 + (i == j)) for i, x in enumerate(other)), bypass) for j in range(3)
        ],
        "us_module_mw": record["us_module"],
    }


def audit_stages(records):
    two = {k: envelope(r) for k, r in records.items()}
    latest = records["2025"]
    w, c, m = [a - b for a, b in zip(latest["world_rate"], latest["mainland_rate"], strict=True)]
    target = two["2025"]["outside_mw"][2]
    bypass = two["2025"]["bypass_mw"]
    extra = target - 2 * w
    if min(w, c, m) <= 0 or min(m, c) < target:
        raise ValueError("revisit bottleneck")
    first, last = two["2024"], two["2025"]
    u, v = [r["outside_mw"] for r in (first, last)]
    diff_c = v[1] - u[1]
    diff_m = v[2] - u[2]
    return {
        "year": two,
        "rates_2025": {
            "outside_mw_year": [w, c, m],
            "target_mw": target,
            "double_wafer_mw": flow(2 * w, c, m, bypass),
            "double_wafer_gap_mw": target - flow(2 * w, c, m, bypass),
            "bypass_needed_mw": extra,
            "required_wafer_multiplier": round(float(Q(target - bypass, w)), 5),
            "us_no_import_cell_gap_mw": latest["us_module"] - latest["us_cell_rate"],
        },
        "gap_growth_threshold": str(Q(diff_c, diff_m)),
        "balance": {
            "change_cells_mw": diff_c,
            "change_modules_mw": diff_m,
            "change_wafer_mw": v[0] - u[0],
        },
        "world_wafer_pct": round(float(100 * Q(latest["mainland"][0], latest["world"][0])), 5),
    }


def imports(root):
    data = {}
    for y, month in [(2023, 12), (2024, 6), (2024, 12), (2025, 6), (2025, 12)]:
        stamp = f"{y}{month:02}"
        data[stamp] = border(root / f"IMDB{stamp[2:]}.ZIP", y, month)
    return data


def mirror(root):
    """UN Comtrade reporter and partner totals. Retain the estimation flags."""
    data = {}
    for file, reporter, flow, partners in (
        ("id-to-us", 360, "X", {842, 0}),
        ("us-id", 842, "M", {360, 418, 0}),
    ):
        batch = json.loads((root / (file + ".json")).read_bytes())["data"]
        pairs = {(a["cmdCode"], a["partnerCode"]) for a in batch}
        expected = {(c.decode(), i) for i in partners for c in STAGES.values()}
        if pairs != expected or len(pairs) != len(batch):
            raise ValueError("missing partner or duplicate flow")
        for row in batch:
            if (
                row["reporterCode"] != reporter
                or row["period"] != "2025"
                or row["flowCode"] != flow
                or row["classificationCode"] != "H6"
                or row["partner2Code"] != 0
                or row["qtyUnitAbbr"] != "u"
                or row["motCode"] != 0
                or row["customsCode"] != "C00"
            ):
                raise ValueError("unexpected UN series")
            if row["cmdCode"] == "854143":
                data[f"{reporter}-{row['partnerCode']}"] = {
                    k: row[k]
                    for k in [
                        "qty",
                        "isQtyEstimated",
                        "netWgt",
                        "isNetWgtEstimated",
                        "altQtyUnitAbbr",
                        "isAggregate",
                        "isReported",
                    ]
                }
    return data


def compare_imports(imports, mirror, latest):
    """Two country comparisons from an apparent inconsistency found after scoring."""
    results = {}
    for place in ["INDONESIA", "LAOS"]:
        a = imports["202512"]["arrivals"][place]
        june = imports["202506"]["arrivals"][place]["watts"]
        production = latest[place.lower() + "_module"] * 10**6
        results[place] = {
            "production_w": production,
            "w_per_item": round(float(Q(a["watts"], a["units"])), 3),
            "excess_over_output_w": a["watts"] - production,
            "consumption_excess_w": a["consumed"] - production,
            "december_minus_june_w": a["watts"] - june,
        }
    d = results["INDONESIA"]
    ship, arrive = mirror["360-842"], mirror["842-360"]
    if (
        not ship["isQtyEstimated"]
        or ship["isNetWgtEstimated"]
        or arrive["isQtyEstimated"]
        or not arrive["isNetWgtEstimated"]
        or "W" in (ship["altQtyUnitAbbr"], arrive["altQtyUnitAbbr"])
    ):
        raise ValueError("recheck the common units")
    indo = imports["202512"]["arrivals"]["INDONESIA"]
    d["later_us_count_difference"] = int(arrive["qty"]) - indo["units"]
    d["net_kg_to_us_share_pct"] = round(100 * ship["netWgt"] / mirror["360-0"]["netWgt"], 3)
    return results


def variation(s):
    """How much do the discrepancies depend on the engineering scenarios?"""
    p = s["year"]["2025"]
    prior = s["year"]["2024"]
    w, c, m = s["rates_2025"]["outside_mw_year"]
    n = p["outside_mw"][2]
    return {
        "extra_usable_cells_for_flat_gap_mw": p["cell_gap_mw"] - prior["cell_gap_mw"],
        "extra_usable_cells_for_flat_gap_three_quarters_mw": str(
            Q(3, 4) * s["balance"]["change_modules_mw"] - s["balance"]["change_cells_mw"]
        ),
        "double_with_bypass_mw": {
            str(b): flow(2 * w, c, m, b) for b in [0, 14449, 30000, 51967, 60000]
        },
        "target_mw": n,
    }


def run(root, records):
    data = audit_stages(records)
    data["sensitivity"] = variation(data)
    data["sensitivity"]["world_cells_minus_wafers_mw"] = {
        y: r["world"][1] - r["world"][0] for y, r in records.items()
    }
    data["imports"] = imports(root)
    data["mirror"] = mirror(root)
    data["comparison"] = compare_imports(data["imports"], data["mirror"], records["2025"])
    return data
