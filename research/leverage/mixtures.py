"""A second denominator for the cooling study. Nominal blend accounting, not molecular origin."""

from collections import Counter, defaultdict
from decimal import Decimal

from openpyxl import load_workbook
from quantities import components, grams

# EPA's 2021 regulatory impact analysis, p. 53. Parts per thousand by mass,
# in column order. Keep every unlisted blend, including R-507A, unresolved.
COLUMNS = ("HFC-32", "HFC-125", "HFC-134a", "HFC-143a")
SPLITS = {
    "R-404A": (0, 440, 40, 520),
    "R-407C": (230, 250, 520, 0),
    "R-410A": (500, 500, 0, 0),
    "R-422D": (0, 651, 315, 0),
    "R-448A": (260, 260, 210, 0),
    "R-449A": (243, 247, 257, 0),
    "R-452A": (110, 590, 0, 0),
    "R-454B": (689, 0, 0, 0),
    "R-507": (0, 500, 0, 500),
    "R-513A": (0, 0, 440, 0),
}


def unpack(lines):
    """Displayed grams times integer parts per thousand give nominal milligrams."""
    accounted = 0
    regulated = Counter()
    for name, mass in lines.items():
        if name.startswith("HFC-"):
            regulated[name] += mass * 1000
        elif name in SPLITS:
            for code, parts in zip(COLUMNS, SPLITS[name], strict=True):
                regulated[code] += mass * parts
        else:
            continue
        accounted += mass * 1000
    return accounted, regulated


def balance(world, known, capacity):
    detail = {}
    for name, total in world.items():
        cn, other = [r[name] for r in known]
        tail = total - cn - other
        if tail < 0 or tail > sum(capacity):
            raise ValueError(f"Check schedules for {name} ({tail})")
        low = cn + max(0, tail - capacity[1])
        high = cn + min(capacity[0], tail)
        detail[name] = {
            "mass_mg": total,
            "known_mg": [cn, other],
            "unexplained_mg": tail,
            "china_mg": [low, high],
        }
    gap = sum(v["unexplained_mg"] for v in detail.values())
    if gap > sum(capacity):
        raise ValueError("No joint mass balance")
    return detail, gap


def contained(book):
    totals, lines = components(book["Imports by Exporting Party"], 2025)
    world = {r[0]: grams(r[2]) * 1000 for r in book["Imports by Year"].values if r[1] == 2025}
    buckets = [Counter(), Counter()]
    capacity = [0, 0]
    other_mass = 0
    perturb = [0, 0]
    for exporter, products in lines.items():
        i = int(exporter != "China")
        mass, mapped = unpack(products)
        # Sensitivity only. Each named blend's HFC-32 fraction could be
        # one percentage point lower. This erodes the route's lower bound.
        perturb[i] += 10 * sum(products.get(k, 0) for k, v in SPLITS.items() if v[0] > 0)
        capacity[i] += totals[exporter] * 1000 - mass
        for name, amt in mapped.items():
            buckets[i][name if name in world else "Other HFCs"] += amt
        other_mass += mass - sum(mapped.values())
    detail, gap = balance(world, buckets, capacity)
    cn, other = detail["HFC-32"]["known_mg"]
    floor = max(0, cn - perturb[0])
    ceiling = world["HFC-32"] - max(0, other - perturb[1])
    return {
        "routes": ["China", "all other exporters"],
        "uncoded_bulk_mg": capacity,
        "known_non_hfc_mg": other_mass,
        "uncoded_hfc_mg": gap,
        "unexplained_non_hfc_mg": sum(capacity) - gap,
        "chemical": detail,
        "HFC-32_one_point_sensitivity_mg": [floor, ceiling],
    }


def reclaims(book):
    rows = list(book.active.values)
    if rows[0][:5] != ("HFCs", "Year", "Detail", "lbs", "kgs"):
        raise ValueError("Unexpected reclamation schema")
    flags = []
    kept = defaultdict(dict)
    for item, y, kind, lb, kg, _ in rows[1:]:
        year = int(y)
        delta = abs(Decimal(str(lb)) * Decimal("0.45359237") - Decimal(str(kg)))
        if delta > max(Decimal("0.05"), Decimal(str(kg)) / 1000):
            flags.append({"year": year, "chemical": item, "form": kind})
        if year == 2025:
            if kind in kept[item] or kind not in ("Blends", "Neat") or delta > Decimal("0.01"):
                raise ValueError("Review reclaimed series")
            kept[item][kind] = round(Decimal(str(kg)) * 1000)
    if len(kept) != 9 or any(len(v) != 2 for v in kept.values()):
        raise ValueError("Missing chemical or type")
    return {"records": len(rows) - 1, "inconsistent_display": flags, "reclaimed_2025_g": dict(kept)}


def collect(src):
    book = load_workbook(src / "epa25.xlsx", read_only=True, data_only=True)
    other = load_workbook(src / "reclaim.xlsx", read_only=True, data_only=True)
    try:
        return {"balance": contained(book), "reclamation": reclaims(other)}
    finally:
        book.close()
        other.close()
