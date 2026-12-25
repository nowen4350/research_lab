"""Nominal capacity constraints by published industry. Not a product-output conversion."""

import json
import re
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).parent
SELECTED = {"31-33", "3334", "3364", "3365,6,9", "334413", "3336", "3313", "3353"}
REGIMES = {"normal": "FULL Utilization Rates", "emergency": "EMERGENCY Utilization Rates"}


def tenths(v):
    if type(v) not in (float, int) or round(v * 10) != v * 10:
        raise ValueError("Expected a tenth of a percentage point")
    return int(v * 10)


def summary(u):
    if not 0 < u <= 1000:
        raise ValueError("Invalid utilization")
    return {
        "tenths": u,
        "max_ratio": round(1000 / u, 5),
        "nominal_double": 2 * u <= 1000,
        "extra_pct_of_cap_for_double": max(0, 2 * u - 1000) / 10,
    }


def sheet(rows):
    groups = {}
    for row in rows:
        raw = str(row[0]).strip().split()
        code = raw[0] if raw else ""
        if not re.fullmatch("3[1-3][0-9,-]*", code):
            continue
        if code == "3365-9":
            code = "3365,6,9"
        if code in groups:
            raise ValueError(code)
        if not isinstance(row[3], int | float):
            groups[code] = None
            continue
        u = tenths(row[3])
        tiny = row[4] == "Z"
        se = 0.5 if tiny else tenths(row[4])
        groups[code] = summary(u) | {
            "se_tenths": "<0.5" if tiny else se,
            "low_coverage": row[2] == "c",
            "fits_even_high": 2 * (u + 2 * se) <= 1000,
            "fails_even_low": 2 * (u - 2 * se) > 1000,
        }
    selected = (SELECTED - {"3353"}) | ({"3353-9"} if "3353-9" in groups else {"3353"})
    if len(groups) != 91 or not selected <= groups.keys():
        raise ValueError(f"Check manufacturing boundaries {len(groups)} {selected - groups.keys()}")
    detail = {k: v for k, v in groups.items() if k != "31-33" and v}
    return {
        "selected": {k: groups[k] for k in sorted(selected)},
        "detail_rows": len(detail),
        "suppressed": [k for k, v in groups.items() if not v],
        "point_fits": sum(q["nominal_double"] for q in detail.values()),
        "fits_high": sum(q["fits_even_high"] for q in detail.values()),
        "fails_low": sum(q["fails_even_low"] for q in detail.values()),
        "low_coverage": sum(q["low_coverage"] for q in detail.values()),
    }


def survey(rows):
    columns = {"materials": 5, "orders": 8, "labor": 11, "equipment": 17}
    answers = {}
    for row in rows:
        if str(row[0]) not in ("333", "336"):
            continue
        rates = {q: tenths(row[j]) for q, j in columns.items()}
        x, y = rates["labor"], rates["materials"]
        answers[str(row[0])] = {
            "points_tenths": rates,
            "se_tenths": {q: tenths(row[j + 1]) for q, j in columns.items()},
            "labor_or_materials_tenths": [max(x, y), min(1000, x + y)],
        }
    if len(answers) != 2:
        raise ValueError("Check reported industry groups")
    return answers


def run(root):
    results = {}
    for y, q in [(2025, n) for n in range(1, 5)] + [(2026, n) for n in range(1, 4)]:
        data = load_workbook(root / f"qpc{y}-{q}.xlsx", read_only=True, data_only=True)
        try:
            quarter = f"{y}Q{q}"
            if f"{y} Quarter {q}" not in data["Introduction"]["A1"].value:
                raise ValueError("Quarter mismatch")
            results[quarter] = {k: sheet(data[v].values) for k, v in REGIMES.items()}
            if quarter == "2026Q3":
                reasons = survey(data["Table 3b"].values)
        finally:
            data.close()
    nbs = json.loads((HERE / "published-rates.json").read_bytes())
    return {
        "us": results,
        "us_2026q3_reasons": reasons,
        "china_2026q3": {k: summary(v) for k, v in nbs["tenths"].items()},
    }
