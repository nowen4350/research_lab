"""An annual balance in kilograms. All scenarios hold a stated physical target fixed."""

import csv
from collections import defaultdict
from fractions import Fraction

from mineral_review import norm
from pypdf import PdfReader

UNITS = {"Metric tons": 1_000, "Thousand metric tons": 1_000_000}
FORMS = {
    "Copper": ("Mine, copper content", "Copper content"),
    "Antimony": ("Ore and concentrate, antimony content", "Antimony content"),
    "Graphite (natural)": ("Concentrate",) * 2,
    "Silver": ("Silver content",) * 2,
    "Silicon": ("Silicon metal, gross weight",) * 2,
    "Niobium": ("Ore and concentrate, niobium content",) * 2,
    "Potash": ("Potassium oxide (K2O) equivalent",) * 2,
    "Tungsten": ("Tungsten content",) * 2,
}
WORLD = "World"
REST = "Rest of the world"


def balance(need, capacity, reserved=0, other=0):
    if min(need, capacity, reserved, other) < 0 or reserved > capacity:
        raise ValueError("Invalid physical balance")
    return max(0, need + reserved - capacity - other)


def pct(mass, total):
    if mass < 0 or total <= 0:
        raise ValueError("Bad share")
    return round(100 * mass / total, 4)


def quantity(r):
    if r["Quantity"] == "W":
        if (r["Data_type"], r["Geographic_Region"]) != ("Production", "United States"):
            raise ValueError("Review withheld series")
        return None
    mass = Fraction(r["Quantity"]) * UNITS[r["Unit_MEAS"]]
    if mass < 0 or mass.denominator != 1:
        raise ValueError("Expected whole kilograms")
    return int(mass)


def data(root):
    series = defaultdict(dict)
    empty = 0
    with (root / "capacities.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not any(r.values()):
                empty += 1
                continue
            commodity = r["Mineral_Commodity"]
            kind = r["Data_type"]
            form = FORMS[commodity][("Production", "Capacity").index(kind)]
            if r["Form"] != form or r.get("") or None in r:
                raise ValueError("Form or schema changed")
            key = commodity, kind, int(r["Year"])
            loc = r["Geographic_Region"]
            if not loc or loc in series[key]:
                raise ValueError("Duplicate or absent area")
            series[key][loc] = quantity(r)
    total = sum(map(len, series.values()))
    if not total or len(series) != 8 * (7 + 8) or total != 1439 or empty != 839:
        raise ValueError("Check USGS outlook table coverage")
    return series, {"data": total, "blank": empty}


def screen(production, cap, future):
    world = production[WORLD]
    all_cap = cap[WORLD]
    unique = [key for key in cap if key != WORLD]
    if len(unique) < 2 or any(v is None for v in cap.values()):
        raise ValueError("Incomplete capacity")
    gap = sum(cap[key] for key in unique) - all_cap
    if abs(gap) > 1000:
        raise ValueError("Review country sum versus published capacity")
    lead = max(unique, key=cap.get)
    if lead == REST or sum(cap[k] == cap[lead] for k in unique) > 1:
        raise ValueError("Leader unidentified")
    outer = all_cap - cap[lead]
    subtotal = sum(v for k, v in production.items() if k not in (WORLD, lead) and v is not None)
    inc = future - all_cap
    if inc < 0 or world > all_cap or min(world, outer, production[lead]) <= 0:
        raise ValueError("Check positive quantities and net addition assumption")
    lost = balance(world, outer)
    above = [
        k for k in unique if k != REST and production.get(k) is not None and production[k] > cap[k]
    ]
    return {
        "leader": lead,
        "output": world,
        "output_excludes_us": production.get("United States", 0) is None,
        "output_leader": production[lead],
        "output_elsewhere_sum": subtotal,
        "capacity": all_cap,
        "capacity_leader": cap[lead],
        "outside": outer,
        "country_sum_less_total": gap,
        "countries_over_nameplate": len(above),
        "capacity_share_pct": pct(cap[lead], all_cap),
        "output_share_pct": pct(production[lead], world),
        "output_over_capacity_pct": pct(world, all_cap),
        "uncovered": lost,
        "uncovered_pct": pct(lost, world),
        "uncovered_at_90_pct": balance(world, 9 * outer // 10),
        "uncovered_at_110_pct": balance(world, 11 * outer // 10),
        "required_pct": pct(world, outer),
        "outlook_2030": future,
        "net_change_pct": pct(inc, all_cap),
        "uncovered_if_all_growth_outside": balance(world, outer + inc),
        "uncovered_if_growth_plus_10_pct": balance(world, 11 * (outer + inc) // 10),
    }


def niobium(root, nb, trade):
    chapter = PdfReader(root / "mcs2026.pdf").pages
    a = norm(chapter[137].extract_text())
    b = norm(chapter[138].extract_text())
    if not all(
        t in a
        for t in (
            "Apparent3 7,240 8,440 9,100 9,340 9,900",
            "Reported4 6,110 7,230 7,110 6,600 6,700",
            "Total imports: Brazil, 67%; Canada, 28%",
        )
    ) or not all(
        t in b
        for t in (
            "65% niobium content in ferroniobium",
            "4Only includes ferroniobium and nickel niobium",
        )
    ):
        raise ValueError("Review consumption or content assumption")
    outer = nb["outside"]
    last = trade["pairs"]["720293"]["last"]
    if last["leaders"] != ["BRA"] or nb["leader"] != "Brazil":
        raise ValueError("Review leader")
    demand = 9900000
    subset = 6700000
    return {
        "apparent": demand,
        "reported_subset": subset,
        "spare_at_full": outer - demand,
        "share_required_pct": pct(demand, outer),
        "limited_share_required_pct": pct(subset, outer),
        "at_90_pct": balance(demand, 9 * outer // 10),
        "at_95_pct": balance(demand, 95 * outer // 100),
        "if_output_elsewhere": balance(demand, nb["output_elsewhere_sum"]),
        "if_world_less_leader": balance(demand, nb["output"] - nb["output_leader"]),
        "ferroniobium_assumed_content_kg": {
            k: str(Fraction(last[k]) * 65 / 100) for k in ("kg", "first_kg")
        },
    }


def build(root, trade):
    series, coverage = data(root)
    rows = {}
    for k in FORMS:
        rows[k] = screen(
            series[k, "Production", 2025],
            series[k, "Capacity", 2025],
            series[k, "Capacity", 2030][WORLD],
        )
        rows[k]["capacity_path"] = [series[k, "Capacity", t][WORLD] for t in range(2023, 2031)]
    return {
        "coverage": coverage,
        "units": "kg per year",
        "commodities": rows,
        "niobium": niobium(root, rows["Niobium"], trade),
    }
