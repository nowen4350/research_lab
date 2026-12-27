"""Read archived sources. Site observations stay private. Aggregates use physical units."""

import csv
import hashlib
import json
import logging
import math
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import openpyxl
from window import pack

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "power-evidence.json"
BA = ("CISO", "ERCO", "ISNE", "MISO", "NYIS", "PJM", "SWPP", "TVA")
EAST = ("Jiangsu", "Zhejiang", "Anhui", "Fujian", "Shanghai")
MAXIMUM = (14706, 12334, 6354, 5433, 4030)  # 10 MW
ENERGY = (8487, 6780, 3598, 3331, 1984)  # 0.1 TWh
HOURS = {2023: 8760, 2024: 8784, 2025: 8760, 2026: 8016}


def lock(label, docs):
    obj = read(HERE / f"{label}-lock.json")
    if (
        hashlib.sha256((HERE / f"{label}-plan.md").read_bytes()).hexdigest()
        != obj["protocol_sha256"]
    ):
        raise ValueError("Protocol changed")
    if any(docs[k]["sha256"] != v for k, v in obj["inputs"].items()):
        raise ValueError("Protocol inputs changed")
    pred = obj["predictions"]
    if hashlib.sha256(json.dumps(pred).encode()).hexdigest() != obj["predictions_sha256"]:
        raise ValueError("Commitments changed")
    return pred


def verify(root, docs):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    passages = 0
    for name, doc in docs.items():
        path = root / name
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != doc["sha256"]:
                raise ValueError(f"Source changed: {name}")
        if doc.get("checks"):
            anchors(path, doc, compact=True)
            passages += len(doc["checks"])
    if not docs or not passages:
        raise ValueError("Empty ledger")
    print(f"Verified {len(docs)} sources and {passages} source passages")


def grid(root, names):
    files = sorted(str(root / k) for k in names if k.startswith("EIA930_BALANCE_"))
    if len(files) != 8:
        raise ValueError("Half-year file missing")
    # Same fixed Pacific clock as research/data-centers/hours.sql, labeled by start.
    sql = """
    WITH data AS (
      SELECT "Balancing Authority" AS ba,
        strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p') -
          INTERVAL 9 HOUR AS h,
        "Demand (MW) (Adjusted)"::INT AS demand,
        "Demand Forecast (MW)"::INT AS forecast,
        "Demand (MW)"::INT AS unadjusted
      FROM read_csv(?, header=true, all_varchar=true, union_by_name=true)
      WHERE "Balancing Authority" IN ?
    )
    SELECT * FROM data
    WHERE h >= TIMESTAMP '2023-01-01' AND h < TIMESTAMP '2026-12-01'
    ORDER BY ba, h
    """
    series = {year: {k: [] for k in BA} for year in HOURS}
    with duckdb.connect(config={"threads": 3, "memory_limit": "2GiB"}) as db:
        cursor = db.execute(sql, [files, BA])
        while batch := cursor.fetchmany(65536):
            for k, t, d, f, raw in batch:
                values = series[t.year][k]
                if t != datetime(t.year, 1, 1) + timedelta(hours=len(values)):
                    raise ValueError(f"Missing or duplicate hour in {k} at {t}")
                values.append((d, f, raw))
    if any(len(rows) != HOURS[y] for y in HOURS for rows in series[y].values()):
        raise ValueError("Short year")
    return series


def ceilings(series):
    return {k: max(d for d, _, _ in rows if d is not None) for k, rows in series.items()}


def combine(rows, peaks, share=5, *, optimistic=False, index=0):
    """Job demand is share percent of local peak. Measure in 10 kW."""
    profiles = []
    absent = set()
    for k, data in rows.items():
        p = peaks[k]
        b = share * p
        profile = []
        for i, row in enumerate(data):
            v = row[index]
            if v is None:
                absent.add(i)
                profile.append(b if optimistic else 0)
            else:
                profile.append(min(b, 100 * max(0, p - v)))
        profiles.append(profile)
    supply = list(map(sum, zip(*profiles, strict=True)))
    return {
        "supply": pack(supply),
        "full": sum(peaks.values()) * share,
        "local": sum(map(min, profiles)),
        "uncertain_hours": len(absent),
    }


def descending_run(flags):
    best = current = 0
    for flag in flags:
        current = current + 1 if flag else 0
        best = max(best, current)
    return best


def advance(train, test):
    p = max(v for v, _, _ in train if v is not None)
    residual = sorted(d - f for d, f, _ in train if d is not None and f is not None)
    matched = sum(d is not None and f is not None for d, f, _ in test)
    missing = sum(d is None for d, _, _ in test)
    fits = [d is not None and d * 20 <= 19 * p for d, _, _ in test]

    def rule(pct):
        # pct in tenths of one percent
        buffer = max(0, residual[math.ceil(pct * len(residual) / 1000) - 1]) if pct else 0
        choices = [f is not None and (f + buffer) * 20 <= 19 * p for _, f, _ in test]
        good = sum(a and z for a, z in zip(choices, fits, strict=True))
        return [buffer, good, sum(choices) - good]

    return [
        p,
        len(residual),
        matched,
        missing,
        sum(fits),
        descending_run(d is not None and 20 * d > 19 * p for d, _, _ in test),
        *rule(0),
        *rule(990),
        *rule(950),
        *rule(999),
        sum(d == 0 for d, _, _ in test),
        sum(f is None for _, f, _ in test),
    ]


def curves(root):
    wb = openpyxl.load_workbook(root / "curves.xlsx", read_only=True, data_only=True)
    try:
        table = wb["2024 load curve"]
        it = table.iter_rows(values_only=True)
        header = next(it)
        names = [s.split(" (")[0] for s in header[1:32]]
        if header[0] != "Unit: GWh" or len(set(names)) != 31 or any(header[32:]):
            raise ValueError("Workbook coverage or units changed")
        rows = []
        for i, row in enumerate(it):
            if row[0] != datetime(2024, 1, 1) + timedelta(hours=i) or any(row[32:]):
                raise ValueError("Missing time or extra region")
            if any(not math.isfinite(v) or v < 0 for v in row[1:32]):
                raise ValueError("Invalid regional load")
            rows.append(row[1:32])
        if len(rows) != 8784:
            raise ValueError("Short reconstruction")
    finally:
        wb.close()
    return dict(zip(names, zip(*rows, strict=True), strict=True))


def near(values):
    return [round(x, 6) for x in values]


def eastern(loads):
    mx = [max(loads[k]) for k in EAST]
    annual = [round(sum(loads[k]) / 100) for k in EAST]
    if tuple(annual) != ENERGY:
        raise ValueError("Eastern provincial energy discrepancy")
    p = [n / 100 for n in MAXIMUM]
    target = sum(p) / 20
    hours = list(zip(*(loads[k] for k in EAST), strict=True))

    def stats(rows):
        total = [sum(row) for row in rows]
        b = [sum(min(m / 20, max(0, m - z)) for m, z in zip(p, row, strict=True)) for row in rows]
        return near([max(total), min(b), sum(b) / len(b), sum(total) / 1000]) + [
            sum(v < target - 1e-8 for v in b),
            total.index(max(total)),
        ]

    means = [sum(loads[k]) / 8784 for k in EAST]

    def province(i, value, mode):
        x = p[i] / mx[i]
        if mode == "rescale":
            return x * value
        mean = means[i]
        return mean + (value - mean) * (p[i] - mean) / (mx[i] - mean)

    variants = {"original": stats(hours)}
    for mode in ("rescale", "preserve_energy"):
        adjusted = [tuple(province(i, v, mode) for i, v in enumerate(t)) for t in hours]
        if min(map(min, adjusted)) < 0:
            raise ValueError("Reanchoring created a negative load")
        variants[mode] = stats(adjusted)
    js = loads["Jiangsu"]
    stamps = [(7, 8, 13), (8, 5, 11)]
    times = [(datetime(2024, m, d) - datetime(2024, 1, 1)).days * 24 for m, d, _ in stamps]
    return {
        "areas": list(EAST),
        "power_10MW": list(MAXIMUM),
        "energy_100GWh": list(ENERGY),
        "modeled_peaks_GW": near(mx),
        "reported_east": [42100, 24186],
        "jiangsu_dispatch_MW": 135827,
        "jiangsu_dates": [
            [m, d, h, *near([js[t + h], max(js[t : t + 24])])]
            for (m, d, h), t in zip(stamps, times, strict=True)
        ],
        "fields": ["peak GW", "min GW", "avg GW", "TWh", "hours below", "peak index"],
        "variants": variants,
    }


def china(root):
    loads = curves(root)
    national = list(map(sum, zip(*loads.values(), strict=True)))
    total = sum(national)
    maximum = max(national)
    aligned = [v * 9852100 / total for v in national]
    p = max(aligned)
    return {
        "hours": len(national),
        "GWh": round(total),
        "peak_GW": round(maximum, 6),
        "index": national.index(maximum),
        "normalized_peak_GW": round(p, 6),
        "exceed": [
            [
                round(z, 6),
                *[sum(x > z * (1 - f / 100) for x in aligned) for f in (0, 2.5, 5, 7.5, 10)],
            ]
            for z in (p, 1451)
        ],
        "east": eastern(loads),
    }


def annual(root):
    samples = {"USA": {}, "CHN": {}}
    kinds = {"Wind and solar", "Total generation", "Demand"}
    with (root / "electricity.csv").open() as f:
        for r in csv.DictReader(f):
            iso, k = r["ISO 3 code"], r["Electricity source"]
            if iso not in samples or k not in kinds or r["Year"] != "2025":
                continue
            if k in samples[iso]:
                raise ValueError("Repeated release row")
            samples[iso][k] = [
                float(r["Generation (TWh)"]),
                float(r["Generation YoY change (TWh)"]),
            ]
    if any(set(z) != kinds for z in samples.values()):
        raise ValueError("Missing energy data")
    return samples
