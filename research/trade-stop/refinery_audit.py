"""Check quantity units and official reports for two unusual cases. Exploratory."""

import csv
import gzip
import io
import zipfile
from fractions import Fraction as F

from allocation_rules import MONTHS

# Readings checked in files.json. Percentages as tenths, throughput as kt.
MOTIR = {"exports": 787, "value": 1454, "local": 906, "all_value": 1509}
ORLEN = {"Q2": [2330, 2416], "Q3": [2452, 2552]}


def detail(row, store, parse):
    if not row.startswith((b"KR,202", b"LT,202")):
        return
    place, period, product, field, unit, val, _ = row.strip().decode().split(",")
    if not "2025-03" <= period <= "2026-09" or unit not in ("KTONS", "KBBL"):
        return
    if place == "KR" and field not in ("TOTEXPSB", "TOTDEMO"):
        return
    if place == "LT" and (field not in ("REFGROUT", "REFINOBS") or unit != "KTONS"):
        return
    key = place, period, product, field, unit
    if key in store:
        raise ValueError("Ambiguous detail")
    store[key] = parse(val.encode())


def primary(path, store, parse):
    with zipfile.ZipFile(path) as archive:
        (name,) = archive.namelist()
        with archive.open(name) as file, io.BufferedReader(file, 2**20) as raw:
            for row in raw:
                if row.startswith(b"LT,202"):
                    detail(row, store, parse)


def quantity(store, place, year, months, products, field, unit):
    n = 0
    for m in months:
        for code, sign in products.items():
            k = place, f"{year}-{m:02d}", code, field, unit
            v = store[k]
            if v is None or v < 0:
                raise ValueError(k)
            n += sign * v
    if n < 0:
        raise ValueError("Subset error")
    return n


def report(pair):
    x, y = pair
    return {
        "before": round(float(x), 4),
        "after": round(float(y), 4),
        "pct": round(float(100 * y / x), 4) if x else None,
    }


def korea(data):
    months = range(3, 7)
    proxy = {"GASOLINE": 1, "GASDIES": 1, "KEROSENE": 1, "JETKERO": -1}
    tables = {}
    for unit in ("KTONS", "KBBL"):
        tables[unit] = {}
        for key, products in (
            ("proxy", proxy),
            ("gasoline", {"GASOLINE": 1}),
            ("gas_diesel", {"GASDIES": 1}),
            ("all", {"TOTPRODS": 1}),
        ):
            fields = {}
            for field in ("TOTDEMO", "TOTEXPSB"):
                rows = [
                    [quantity(data, "KR", y, [m], products, field, unit) for y in [2025, 2026]]
                    for m in months
                ]
                fields[field] = report([sum(x) for x in zip(*rows, strict=True)])
                if key == "proxy":
                    fields[field]["monthly_pct"] = [report(r)["pct"] for r in rows]
            tables[unit][key] = fields
    q, v = MOTIR["exports"], MOTIR["value"]
    return {
        "tenths_pct": MOTIR,
        "unit_value_ratio": round(v / q, 6),
        "if_rounded": [round((2 * v - 1) / (2 * q + 1), 6), round((2 * v + 1) / (2 * q - 1), 6)],
        "jodi": tables,
    }


def eurostat(path):
    codes = {
        "input": ("RI_OBS", "O4100_TOT"),
        "output": ("TO_RPI_RO", "O4600"),
        "statistical": ("STATDIFF", "O4600"),
        "gasoline": ("TO_RPI_RO", "O4652"),
        "jet": ("TO_RPI_RO", "O4661"),
        "lpg": ("TO_RPI_RO", "O4630"),
    }
    wanted = {f"M,{flow},{code},THS_T,LT": k for k, (flow, code) in codes.items()}
    series = {}
    with gzip.open(path, "rt", encoding="utf-8-sig") as f:
        rows = csv.reader(f, delimiter="\t")
        header, *periods = next(rows)
        if header != r"freq,nrg_bal,siec,unit,geo\TIME_PERIOD":
            raise ValueError(header)
        for name, *items in rows:
            if name in wanted:
                label = wanted[name]
                if label in series:
                    raise ValueError("Duplicate Lithuanian series")
                series[label] = {k.strip(): v.strip() for k, v in zip(periods, items, strict=True)}
    if set(series) != set(codes):
        raise ValueError("Missing Lithuanian comparison")
    q2 = {
        k: [
            round(float(sum(F(series[k][f"{y}-0{m}"]) for m in MONTHS[0])), 3) for y in (2025, 2026)
        ]
        for k in ("input", "output", "statistical")
    }
    tags = {
        k: [series[k][t] for t in ("2025-07", "2025-08", "2026-04", "2026-05", "2026-06")]
        for k in ("gasoline", "jet", "lpg")
    }
    return {
        "q2_kt": q2,
        "jul_aug_2025_then_q2_2026": tags,
        "july_to_august_2025": [
            [float(series[k][t]) for t in ("2025-07", "2025-08")] for k in ("output", "statistical")
        ],
    }


def lithuania(root, store, parse):
    primary(root / "iran-jodi-primary.zip", store, parse)
    rows = {}
    for q, months in enumerate(MONTHS, 2):
        result = {}
        for prod in ("CRUDEOIL", "TOTPRODS", "GASOLINE", "LPG", "GASDIES", "KEROSENE", "RESFUEL"):
            flow = "REFINOBS" if prod == "CRUDEOIL" else "REFGROUT"
            pair = [
                quantity(store, "LT", y, months, {prod: 1}, flow, "KTONS") for y in (2025, 2026)
            ]
            result[prod] = report(pair)
        rows["Q" + str(q)] = result
    return {"jodi_kt": rows, "orlen_crude_kt": ORLEN, "eurostat": eurostat(root / "oil-all.tsv.gz")}
