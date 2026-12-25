"""Domestic versus total exports. Keep re-exports distinct from the mine source."""

import csv
import io
from collections import Counter
from fractions import Fraction
from zipfile import ZipFile

from trade_mass import valid
from world import roster

from data.evidence import read

CODES = {"HS6": "720293", "HS8": "72029300"}


def measure(table, year, end, domestic):
    rows = csv.reader(table)
    fields = next(rows)
    level = fields[1]
    if level not in CODES or len(fields) != 7 + domestic or not fields[-2].startswith("Quantity/"):
        raise ValueError("Review CIMT schema")
    selected = {}
    counts = 0
    months = set()
    labels = set()
    invalid = 0
    for row in rows:
        counts += 1
        if len(row) != len(fields):
            raise ValueError("Incomplete export record")
        months.add(row[0])
        if row[1] != CODES[level]:
            continue
        key = (row[0], row[2], *row[3:-3])
        qty, unit = row[-2:]
        labels.add(unit)
        if key in selected or unit not in ("KGM", "TNE") or not qty.isdecimal():
            invalid += 1
            continue
        selected[key] = int(qty) * (1000 if unit == "TNE" else 1)
    if months != {f"{year}{m:02d}" for m in range(1, end + 1)}:
        raise ValueError("Incomplete calendar")
    return (
        level,
        selected,
        {"scanned": counts, "matched": len(selected), "units": sorted(labels), "invalid": invalid},
    )


def canada(root, year, end, domestic):
    keys = (16, 18) if domestic else (17, 19)
    levels = {}
    stats = {}
    with ZipFile(root / f"cax{'d' if domestic else 't'}{year - 2000}.zip") as z:
        for key in keys:
            (f,) = [s for s in z.namelist() if f"ODPFN0{key}_" in s]
            with z.open(f) as table:
                level, detail, result = measure(
                    io.TextIOWrapper(table, encoding="utf-8-sig"), year, end, domestic
                )
            levels[level] = detail
            stats[level] = result
    if levels.keys() != CODES.keys():
        raise ValueError("Expected both levels")
    mass = {}
    for level, detail in levels.items():
        mass[level] = Counter()
        for key, q in detail.items():
            mass[level][key[:2]] += q
    a, b = levels["HS6"], levels["HS8"]
    gaps = [abs(a[k] - b[k]) for k in a.keys() & b.keys()]
    stats.update(
        unmatched=len(a.keys() ^ b.keys()),
        max_gap=max(gaps, default=None),
        over_500=sum(q > 500 for q in gaps),
        different=sum(q > 0 for q in gaps),
    )
    return mass, stats


def ready(stats, converted):
    if (
        stats["unmatched"]
        or stats["max_gap"] is None
        or stats["max_gap"] > (1000 if converted else 0)
    ):
        return False
    for level in CODES:
        row = stats[level]
        if (
            not row["matched"]
            or row["invalid"]
            or (
                row["units"] != ["KGM"]
                and not (converted and level == "HS6" and row["units"] == ["TNE"])
            )
        ):
            return False
    return True


def split(mass, countries):
    us = sum(v for (_, k), v in mass.items() if k == "US")
    other = sum(v for (_, k), v in mass.items() if k in countries and k != "US")
    return {"us": us, "other": other, "excluded": sum(mass.values()) - us - other}


def decision(a, b, overs, mass, limit, converted):
    if overs or not ready(a, converted) or not ready(b, converted):
        return "open"
    return "pass" if 65 * mass > 100 * limit else "fail"


def compare(root, year, countries, limit):
    end = 10 if year == 2026 else 12
    dx, a = canada(root, year, end, True)
    tx, b = canada(root, year, end, False)
    overs = sum(q > tx[commodity][key] for commodity in CODES for key, q in dx[commodity].items())

    def volumes(data):
        return {commodity: split(data[commodity], countries) for commodity in CODES}

    base = volumes(dx)
    gross = volumes(tx)
    kg = base["HS8"]["other"]
    low = split(dx["HS8"] & dx["HS6"], countries)["other"]
    out = {
        "months": end,
        "domestic": base,
        "total": gross,
        "checks": {"domestic": a, "total": b},
        "lower": low,
        "exceeds_total": overs,
        "strict": decision(a, b, overs, kg, limit, False),
        "converted": decision(a, b, overs, low, limit, True),
        "break_even_pct": round(100 * limit / kg, 5) if kg else None,
        "kg_nb": str(Fraction(65 * kg, 100)),
        "kg_nb_lower": str(Fraction(65 * low, 100)),
    }
    if year == 2025:
        us = valid(read(root / "u2025-720293.json"), year, "720293")
        (row,) = [r for r in us if r["partnerCode"] == 124]
        qty = row["netWgt"]
        ca = gross["HS8"]["us"]
        out["us_mirror"] = {
            "us": qty,
            "ca": ca,
            "estimated": row["isNetWgtEstimated"],
            "diff_pct": round(100 * (ca - qty) / qty, 5) if qty else None,
        }
    return out


def build(root, outlook):
    countries = {r["iso2"] for r in roster(root)}
    spare = outlook["niobium"]["spare_at_full"]
    if spare != 360500 or "US" not in countries:
        raise ValueError("Check locked benchmark")
    return {str(y): compare(root, y, countries, spare) for y in range(2023, 2027)}
