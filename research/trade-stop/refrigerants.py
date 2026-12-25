"""Break-even inventory fractions. Neither physical access nor sale is assumed."""

import json
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).parent


def check(root):
    # Reuse the published mixture allocation, separating grams and milligrams.
    import mixtures
    import quantities

    expected = json.loads((HERE.parent / "leverage" / "mixtures.json").read_bytes())
    if mixtures.collect(root) != expected:
        raise ValueError("Recompute the nominal blend accounting")
    exposure = json.loads((HERE.parent / "leverage" / "quantities.json").read_bytes())["hub"][
        "2025"
    ]
    if quantities.read_workbook(root, 2025) != exposure:
        raise ValueError("Recompute the exporter cells")
    return expected, exposure


def run(root):
    import quantities

    info, exposure = check(root)
    data = load_workbook(root / "epa25.xlsx", read_only=True, data_only=True)

    def amounts(sheet):
        rows = [row for row in data[sheet].values if row[0] in ("HFC-32", "HFC-125")]
        if len(rows) != 2:
            raise ValueError("HFC row layout")
        return {r[0]: quantities.grams(r[1]) for r in rows}

    stock = amounts("EOY Inventory")
    output = amounts("Production Detail")
    data.close()
    result = {}
    for name, g in stock.items():
        chem = info["balance"]["chemical"][name]
        route = chem["china_mg"]
        reclaim = info["reclamation"]["reclaimed_2025_g"][name]
        result[name] = {
            "reported_inventory_g": g,
            "reported_production_g": output[name],
            "reclaimed_g": reclaim,
            "annual_import_mg": chem["mass_mg"],
            "china_exporting_party_mg": route,
            "pct_annual_import": [round(100 * x / chem["mass_mg"], 5) for x in route],
            "pct_stock_for_one_year_loss": [round(100 * x / (g * 1000), 5) for x in route],
            "pct_stock_to_charge_million_A": round(100 * 550 * 1e6 / g, 5),
            "deficit_at_5pct_access_mg": [max(0, x - 50 * g) for x in route],
            "deficit_at_10pct_access_mg": [max(0, x - 100 * g) for x in route],
        }
    products = {}
    for k in ("HFC-32", "R-454B", "R-410A"):
        a, b = exposure["bounds"][k]["China_g"]
        c, d = exposure["bounds"][k]["others_g"]
        products[k] = {
            "pct_reported_product": [round(100 * a / (a + d), 5), round(100 * b / (b + c), 5)]
        }
    return {"contained": result, "standalone_lines": products}
