"""Check archived documents and reconcile two paths through the chip series."""

import csv
import hashlib
import logging
import zipfile
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "execution-evidence.json"
RECEIPTS = HERE / "chip-receipts.json"
DATES = tuple(
    f"{year} Q{q}" for year in range(2022, 2027) for q in range(1, 5) if (year, q) <= (2026, 2)
)
PLACES = {"CN": "China", "US": "United States"}
POWER = "known chip power (GW)"
H = "compute capacity (H100e)"
COUNT = "number of units"


def series(path):
    with zipfile.ZipFile(path) as z:

        def rows(name):
            return list(csv.DictReader(z.read(name).decode().splitlines()))

        country = rows("by_country.csv")
        models = rows("by_country_breakdown.csv")
        if "creativecommons.org/licenses/by/4.0/" not in z.read("README.md").decode():
            raise ValueError("Check license")
    detail = defaultdict(list)
    all_models = set()
    for t in models:
        if t["Country"] not in PLACES.values():
            continue
        key = t["Country"], t["Quarter"], t["Designer"], t["Chip type"]
        if key in all_models or t["Quarter"] not in DATES:
            raise ValueError("Repeated or unknown model")
        detail[key[:2]].append(t)
        all_models.add(key)
    selected = {}
    for row in country:
        if row["Country code"] not in PLACES:
            continue
        key = row["Country"], row["Quarter"]
        if key in selected or PLACES[row["Country code"]] != key[0] or row["Provisional"] != "No":
            raise ValueError("Duplicate, relabeled or provisional destination")
        selected[key] = row
    if set(selected) != {(a, b) for a in PLACES.values() for b in DATES} or len(all_models) != 218:
        raise ValueError("Unexpected series coverage")
    return selected, detail


def projection(path):
    destinations, detail = series(path)
    errors = defaultdict(Q)
    result = {}
    for code, name in PLACES.items():
        country = {}
        running = defaultdict(Q)
        for t, q in enumerate(DATES):
            row = destinations[name, q]
            variants = detail[name, q]
            for unit in [COUNT, H, POWER]:
                running[unit] += Q(row["Quarterly " + unit])
                value = Q(row["Cumulative " + unit])
                aggregated = sum(Q(item["Cumulative " + unit]) for item in variants)
                # Both totals and contributors round at publication.
                step = Q(1, 10**10) if unit == POWER else Q(1, 10)
                for key, other, n in (
                    ("quarter", running[unit], t + 1),
                    ("type", aggregated, len(variants)),
                ):
                    gap = abs(other - value)
                    if gap > (n + 1) * step / 2:
                        raise ValueError("Check " + key + " reconciliation")
                    k = key + " " + unit
                    errors[k] = max(errors[k], gap)
            if q[-1] != "4" and q != DATES[-1]:
                continue

            def interval(unit, row=row):
                values = [Q(row["Cumulative " + unit + e]) for e in (" (low)", "", " (high)")]
                if sorted(values) != values or values[0] <= 0:
                    raise ValueError("Bad structural envelope")
                if unit != POWER:
                    if any((x * 10).denominator != 1 for x in values):
                        raise ValueError("Check decimal precision")
                    return [int(x * 10) for x in values]
                return [round(x * 10**6) for x in values]

            missing = Q(row["Cumulative units with unknown chip power"])
            if (missing > 0) != (not row["Cumulative chip power (GW)"]):
                raise ValueError("Unknown nameplate power")
            country[q] = {
                "tenths_H": interval(H),
                "tenths_chips": interval(COUNT),
                "known_kW": interval(POWER),
                "missing_chips": str(missing),
            }
            if q == "2025 Q4":
                groups = {"H100/H800": ["H100/H800"]}
                if code == "CN":
                    groups.update(
                        {
                            "910C": ["Ascend 910C"],
                            "H20": ["H20"],
                            "Chinese_design": ["Siyuan 590", "Ascend 910B", "Ascend 910C"],
                        }
                    )

                def subset(chips, variants=variants):
                    items = [m for m in variants if m["Chip type"] in chips]
                    if len(items) != len(chips) or len({a["Chip type"] for a in items}) != len(
                        items
                    ):
                        raise ValueError("Missing or repeated design")

                    def total(metric):
                        return sum(Q(m["Cumulative " + metric]) for m in items)

                    return [int(total(COUNT) * 10), int(total(H) * 10), round(total(POWER) * 10**6)]

                country[q]["groups"] = {g: subset(chips) for g, chips in groups.items()}
        result[code] = country
    return {
        "by_location": result,
        "group_columns": ["tenths_chips", "tenths_H", "known_kW"],
        "checked": [len(destinations), sum(map(len, detail.values()))],
        "max_discrepancy": {k: str(v) for k, v in errors.items()},
    }


def audit(root):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    directory = root / "power-paths" / "work"
    records = read(LEDGER)["documents"]
    n = 0
    for name, entry in records.items():
        path = directory / name
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError("Changed input " + name)
        if name != "ai-trade.zip":
            anchors(path, entry, compact=True)
            n += len(entry["checks"])
    if n < 1 or len(records) != 13:
        raise ValueError("No evidence")
    if projection(directory / "ai-trade.zip") != read(RECEIPTS):
        raise ValueError("Rebuild the arrival table")
    print(f"Checked {len(records)} records, {n} passages and 36 quarterly totals")
