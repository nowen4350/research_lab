"""Additional physical audits of inputs and domestic production. All flows are gross."""

import csv
import io
import json
from fractions import Fraction as Q
from zipfile import ZipFile

from solar_battery import MANIFEST
from stop180_inputs import HORIZON

from research.advantage.pv import border
from research.reallocation.trade_tape import CHINA, read_month

CRUDE = "2818101000"
CARBIDE = "2849201000"
SHORT_TON = Q("0.90718474")  # metric tonnes per short ton


def detail(path, table):
    with ZipFile(path) as f, f.open(f"{table}.dat") as data:
        for row in csv.DictReader(io.TextIOWrapper(data, encoding="latin1"), delimiter="|"):
            if row.get("#GEO_ID", row.get("GEO_ID")) == "0100000US":
                yield row


def industries(raw):
    # Avoid crossing the 2022 revision for six-digit codes that changed.
    details = {}
    for year, name, table, code, s, f in [
        (
            2024,
            "2024-AIES31BASIC01",
            "AIES31BASIC01",
            "NAICS2017",
            "INV_E_MAT_VAL",
            "EXPS_MAT_DVAL",
        ),
        (2022, "EC2231BASIC", "EC2231BASIC", "NAICS2022", "INVMATE", "CSTMPRT"),
    ]:
        selected = [
            "324110",
            "327910",
            "333415",
            "334413",
            "3361",
            "33611",
            "3362",
            "3363",
            "336320",
            "3364",
            "336411",
        ]
        panel = {}
        for row in detail(raw / (name + ".zip"), table):
            k = row[code]
            if k in selected:
                if (
                    k in panel
                    or row["YEAR"] != str(year)
                    or row[s + "_F"].strip()
                    or row[f + "_F"].strip()
                    or not row[s].isdigit()
                    or not row[f].isdigit()
                ):
                    raise ValueError(f"Suppressed or revised material row {k}")
                panel[k] = {
                    "inventory_thousands": int(row[s]),
                    "annual_thousands": int(row[f]),
                    "days": round(365 * int(row[s]) / int(row[f]), 5),
                }
        if set(panel) != set(selected):
            raise ValueError("Missing manufacturing detail")
        details[str(year)] = panel
    checks = {}
    for row in detail(raw / "EC2231MATFUEL.zip", "EC2231MATFUEL"):
        k = row["NAICS2022"]
        value = row["MATFUEL"]
        if k in ("324110", "336110") and row["M_FI"] == "M":
            dest = checks.setdefault(k, {})
            if not row["MATFUELCOST_F"].strip():
                dest[value] = int(row["MATFUELCOST"])
    out = {}
    for k, items in (
        ("324110", ["21111103", "21111106"]),
        ("336110", ["33441310", "33632000", "33635000"]),
    ):
        panel = checks[k]
        total = panel["00772000"]
        if total != details["2022"][k if k == "324110" else "33611"]["annual_thousands"]:
            raise ValueError("Mismatch in cost of materials")
        out[k] = {i: round(100 * panel[i] / total, 5) for i in items}
    return {"inventories": details, "selected_materials_cost_pct_2022": out}


def pv(root):
    """Reconcile using two different trade definitions and a deliberately broader scope.
    A general arrival and an entry for consumption can refer to the same cell.
    """
    observations = {}
    for month in [3, 6, 9, 10]:
        row = border(root / f"stop180/raw/IMDB26{month:02}.ZIP", 2026, month)
        cell = row["reconciled"]["8541420010"]
        observations[str(month)] = {
            "cspv_general_w": cell[1],
            "cspv_consumption_w": cell[3],
            "both_general_w": row["cells"]["general_w"],
            "both_consumption_w": row["cells"]["consumption_w"],
            "both_cn_general_w": row["cells"]["china_w"],
            "tape_rows": row["scanned"],
        }
    inputs = json.loads(MANIFEST.read_text(), parse_float=Q)["files"]["solar.pdf"]["facts"]
    output = Q(inputs["q1_kw"], 10**6)
    draw = Q(inputs["stock_kw"] - inputs["march_kw"], 10**6)
    domestic = inputs["cell_capacity_gw"] * Q(90, 365)
    shipments = Q(inputs["q1_shipped_kw"], 10**6)
    gaps = {"shipment": output - shipments - domestic}
    for name, value in observations["3"].items():
        if name.endswith(("_general_w", "_consumption_w")) and "_cn_" not in name:
            gaps[name[:-2]] = output - Q(value, 10**9) - draw - domestic
    return {
        "cumulative_2026": observations,
        "q1_draw_gw": round(float(draw), 6),
        "q1_unresolved_gw": {k: round(float(v), 6) for k, v in gaps.items()},
    }


def crude(tape, code):
    unit = tape.legend[code.encode()][1]
    if unit != (b"T" if code == CRUDE else b"KG"):
        raise ValueError("Check crude tonnes or kilograms")
    legs = tape.origin[code.encode()]
    scale = 1 if unit == b"T" else 1000
    out = {}
    for i, name in enumerate(["general", "consumption"]):
        total = sum(v[i] for v in legs.values())
        cn = legs[CHINA][i]
        if not 0 < cn <= total:
            raise ValueError("Review import flows")
        out[name] = {
            "total_t": total / scale,
            "china_t": cn / scale,
            "china_pct": round(100 * cn / total, 4),
        }
    return out


def refinery_ceiling(available, days):
    """Annualized processed output that can be sustained with the indicated
    alternative feed and initial cover in days of the target run."""
    return Q(available) * HORIZON / (HORIZON - days)


def abrasives(root, cases):
    """All non-China raw imports are generously awarded to US producers.
    No credit for importing the refined good as American refining.
    """
    flows = {}
    for period in ("201812", "202512", "202606"):
        folder = root / ("stop180/raw" if period == "202606" else "reallocation/v1")
        tape = read_month(folder, period)
        flows[period] = {c: crude(tape, c) for c in (CRUDE, CARBIDE)}
        flows[period]["checks"] = tape.checks
    old = flows["201812"][CRUDE]["consumption"]
    # USGS estimates rounded to the nearest 5,000 t. Even the top of the rounding
    # interval and the entire combined Canada-US amount are given to US refiners.
    p18 = cases["production_2018_short_t"] * SHORT_TON
    alternatives = {
        "census": int(old["total_t"] - old["china_t"]),
        "yearbook": cases["yearbook_world_t"] - cases["yearbook_china_t"],
    }
    bounds = {}
    for key, value in alternatives.items():
        inflow = value + cases["combined_2018_t"] + 2500
        bounds[key] = {
            "other_t_year": inflow,
            "short_tonnes_180d_by_stock_days": {
                str(d): round(float(max(0, ((HORIZON - d) * p18 - HORIZON * inflow) / 365)), 3)
                for d in (0, 15, 30, 60, 90, 120)
            },
            "initial_days_for_full": round(float(HORIZON * (1 - inflow / p18)), 3),
        }
    current = {}
    for name, days, combined in [
        ("202512", 365, cases["combined_2025_t"] + 2500),
        ("202606", 181, cases["combined_h1_26_t"] + 5000),
    ]:
        counts = flows[name][CRUDE]["consumption"]
        other = Q(int(counts["total_t"] - counts["china_t"]) + combined, days) * 365
        current[name] = {
            "other_plus_cap_t_year": round(float(other), 3),
            "sustainable_t_year_by_stock_days": {
                str(d): round(float(refinery_ceiling(other, d)), 3)
                for d in (0, 15, 30, 60, 90, 120)
            },
        }
    return {
        "period": flows,
        "benchmark_2018_short_t": cases["production_2018_short_t"],
        "benchmark_2018_t": round(float(p18), 3),
        "historical_test": bounds,
        "current": current,
    }
