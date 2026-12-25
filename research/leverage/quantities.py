"""Physical quantities. Treat reported routes, import partners and end uses separately."""

import json
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction

from customs import HERE, grade, locked, validate
from openpyxl import load_workbook

CODES = ("841510", "841430", "860900")
PRODUCTS = (
    "HFC-32",
    "R-454B",
    "R-410A",
    "HFC-134a",
    "HFC-143a",
    "R-404A",
    "HFC-227ea",
    "HFC-236fa",
)
GRAMS = 10**6


def read(path):
    return json.loads(path.read_bytes(), parse_float=Decimal)


def grams(value):
    return round(Decimal(str(value)) * GRAMS)


def equipment(root):
    output = {}
    titles = defaultdict(set)
    for year in range(2018, 2026):
        doc = read(root / f"items{year}.json")
        rows = doc["data"]
        if len(rows) != doc["count"] or not 0 < len(rows) < 500:
            raise ValueError("Unexpected coverage")
        if {r["cmdCode"] for r in rows} != set(CODES):
            raise ValueError("Unexpected products")
        result = {}
        for code in CODES:
            part = [x for x in rows if x["cmdCode"] == code]
            qty = {}
            edition = "H5" if year < 2022 else "H6"
            skip = code == "860900" and year < 2020
            for r in part:
                validate(r, year, code)
                titles[code].add(r["cmdDesc"])
                partner = r["partnerCode"]
                if r["classificationCode"] != edition or partner in qty:
                    raise ValueError("Classification or duplicate partner")
                amount = r["qty"]
                if skip:
                    if (r["qtyUnitCode"], amount, r["isQtyEstimated"]) != (-1, 0, True):
                        raise ValueError("Container reporting changed")
                elif (
                    r["qtyUnitCode"] != 5
                    or r["qtyUnitAbbr"] != "u"
                    or r["isQtyEstimated"] is not False
                    or amount < 0
                    or amount != int(amount)
                ):
                    raise ValueError("Expected reported unit count")
                qty[partner] = int(amount)
            if sum(qty.values()) != 2 * qty[0] or (not skip and not (0 < qty[156] < qty[0])):
                raise ValueError("Partner rows do not reconcile")
            result[code] = {
                "rows": len(part),
                "edition": edition,
                "units": None
                if skip
                else {
                    key: qty[pid] for key, pid in (("world", 0), ("China", 156), ("Thailand", 764))
                },
            }
        output[str(year)] = result
    if any(len(s) != 1 for s in titles.values()):
        raise ValueError("Check product descriptions across HS editions")
    return {"series": output, "definitions": {code: next(iter(s)) for code, s in titles.items()}}


def components(sheet, year):
    idx = 1 if year == 2024 else 3
    totals = {}
    lines = defaultdict(dict)
    if str(year) not in str(sheet["A1"].value):
        raise ValueError("Wrong EPA workbook")
    for row in sheet.values:
        if not isinstance(row[idx], (int, float)):
            continue
        name = row[0]
        total = grams(row[idx])
        if not name or total <= 0 or totals.setdefault(name, total) != total:
            raise ValueError("Inconsistent country total")
        if year == 2025:
            key = row[4]
            if not key or key in lines[name] or row[5] < 0:
                raise ValueError("Repeated chemical or negative mass")
            lines[name][key] = grams(row[5])
    if not totals or (year == 2025 and set(totals) != set(lines)):
        raise ValueError("Empty schedule")
    return totals, lines


def interval(total, items, product):
    """In grams. Give rounding slack to the residual, never exceed the last rank."""
    n = len(items)
    residual = total - sum(items.values())
    # Independently rounding the total and n cells to nearest gram costs <= (n+1)/2.
    slack = (n + 2) // 2
    if (
        not 1 <= n <= 10
        or residual < -slack
        or (n < 10 and residual > slack)
        or min(items.values()) < 0
    ):
        raise ValueError("Inconsistent top-ten list")
    if product in items:
        return (items[product], items[product])
    if n < 10:
        return (0, 0)
    return 0, min(min(items.values()), residual + slack)


def envelope(totals, lines, product):
    bounds = {k: interval(total, lines[k], product) for k, total in totals.items()}
    cn = bounds.pop("China")
    outside = tuple(map(sum, zip(*bounds.values(), strict=True)))
    return {"China_g": list(cn), "others_g": list(outside)}


def stats(year, book):
    t, v = components(book["Imports by Exporting Party"], year)
    named = ["China", "India", "United Arab Emirates"]
    result = {
        "exporter_count": len(t),
        "bulk_g": sum(t.values()),
        "exporter_g": {k: t[k] for k in named},
    }
    if year == 2025:
        result.update(
            {
                "displayed": sum(map(len, v.values())),
                "if_repeated_g": sum(t[k] * len(v[k]) for k in t),
                "censored": {
                    k: {"last_g": min(s.values()), "residual_g": t[k] - sum(s.values())}
                    for k, s in sorted(v.items())
                    if len(s) == 10
                },
                "bounds": {m: envelope(t, v, m) for m in PRODUCTS},
            }
        )
    # Different schedules. Never use the chemical flow as the country denominator.
    for sheet, key in (("Imports by Year", "chemical_import_g"), ("EOY Inventory", "year_end_g")):
        selected = {}
        for row in book[sheet].values:
            if row[0] not in PRODUCTS or (key == "chemical_import_g" and row[1] != year):
                continue
            if row[0] in selected:
                raise ValueError("Two versions of chemical total")
            selected[row[0]] = grams(row[2 if key == "chemical_import_g" else 1])
        if set(selected) != {x for x in PRODUCTS if x.startswith("HFC-")}:
            raise ValueError("Missing chemical")
        result[key] = selected
    return result


def read_workbook(root, year):
    book = load_workbook(root / f"epa{year % 100}.xlsx", read_only=True, data_only=True)
    try:
        return stats(year, book)
    finally:
        book.close()


def compare(root):
    if json.loads((HERE / "customs-lock.json").read_bytes()) != locked():
        raise ValueError("Customs protocol changed")
    doc = read(root / "difluoro.json")
    decision = grade(doc)
    partner = {str(r["partnerCode"]): str(r["netWgt"]) for r in doc["data"] if r["partnerCode"]}
    return {
        "customs": decision,
        "displayed_kg": partner,
        "equipment": equipment(root),
        "hub": {str(y): read_workbook(root, y) for y in (2024, 2025)},
    }


def shares(b):
    x, y = b["China_g"]
    z, w = b["others_g"]
    if not 0 <= x <= y or not 0 <= z <= w or min(x + w, y + z) <= 0:
        raise ValueError("Invalid cell range")
    return Fraction(x, x + w), Fraction(y, y + z)


def check(output):
    h = output["hub"]["2025"]
    bounds = h["bounds"]
    if any(not 0 <= a <= b <= 1 for a, b in map(shares, bounds.values())):
        raise ValueError("Unordered fractions")
    if sum(x["residual_g"] for x in h["censored"].values()) <= 0:
        raise ValueError("No omitted data")
    if shares(bounds["HFC-32"])[1] >= Fraction(1, 100):
        raise ValueError("Recheck forecast premise")
    d = output["customs"]
    if sum(map(Decimal, output["displayed_kg"].values())) - Decimal(d["world_kg"]) != Decimal(
        d["partner_gap_kg"]
    ):
        raise ValueError("Reconcile partner mass")
    return len(bounds)
