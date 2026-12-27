"""Keep material demand forecasts, production coverage and annual prices separate."""

import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent
LEDGER = HERE / "metalfutures-files.json"
PAGES = {
    "Copper": (347, "kt Cu"),
    "Lithium": (350, "kt Li"),
    "Nickel": (353, "kt Ni"),
    "Cobalt": (356, "kt Co"),
    "Graphite": (359, "kt"),
    "Rare earth elements": (362, "kt REE"),
}
PRICES = [
    "Aluminum",
    "Copper",
    "Iron ore",
    "Lead",
    "Nickel",
    "Tin",
    "Zinc",
    "Gold",
    "Silver",
    "Platinum",
]


def cells(text):
    # Annex entries group thousands with a space. Use 11 printed column positions.
    words = text.split("Total demand ")[1].split(" Share of clean energy")[0].split()
    return words


def read_data(root, reviewed):
    src = read(LEDGER)
    folder = root / "metalfutures/v1"
    path = archived(folder, "iea", src["iea"])
    anchors(path, src["iea"], compact=True)
    reader = PdfReader(path)
    for name, (pg, unit) in PAGES.items():
        s = " ".join(reader.pages[pg - 1].extract_text().split())
        if (
            name + " demand" not in s
            or f"Unit: {unit} 2021 2025 " not in s
            or s.count("2030 2040 2050") != 3
        ):
            raise ValueError(f"Verify headers on page {pg}")
        if cells(s) != " ".join(f"{x:,}".replace(",", " ") for x in reviewed[name]).split():
            raise ValueError(f"Recheck the transcribed row on page {pg}")
    price = folder / "forecast.xlsx"
    if (
        price.stat().st_size != src["forecast"]["bytes"]
        or hashlib.sha256(price.read_bytes()).hexdigest() != src["forecast"]["sha256"]
    ):
        raise ValueError("Recheck price workbook")
    book = load_workbook(price, read_only=True, data_only=True)
    try:
        table = list(book[src["forecast"]["sheet"]].values)
    finally:
        book.close()
    if table[3][10:13] != ("2026f", "2027f", "2028f"):
        raise ValueError("Check forecast columns")
    result = {}
    for i in [*range(82, 89), 91, 92, 93]:
        row = table[i - 1]
        result[(row[0] or row[1]).strip()] = [row[6], *row[10:13]]
    return result


def growth(a, b, years):
    if min(a, b, years) <= 0:
        raise ValueError("Check positive levels and years")
    return round(100 * ((b / a) ** (1 / years) - 1), 4)


def compare(demand, prices):
    if set(demand) != set(PAGES) or set(prices) != set(PRICES):
        raise ValueError("Missing series")
    annual = {}
    for k, x in demand.items():
        if len(x) != 11 or min(x) <= 0:
            raise ValueError("Review all historical and scenario cells")
        annual[k] = {
            policy: growth(x[1], x[idx], 15)
            for policy, idx in [("CPS", 3), ("STEPS", 6), ("HDS", 9)]
        }
    for k, (unit, *values) in prices.items():
        expected = "$/toz" if k in PRICES[-3:] else "$/dmt" if k == "Iron ore" else "$/mt"
        if unit != expected or len(values) != 3 or min(values) <= 0:
            raise ValueError("Check quote unit and dates")
    sp = read(LEDGER)["sp"]
    return {
        "demand_kt": demand,
        "unit_and_annual_prices": prices,
        "cagr_pct_2025_2040": annual,
        "price_change_pct_2026_2028": {
            k: round(100 * (v[3] / v[1] - 1), 3) for k, v in prices.items()
        },
        "sp_copper_cagr_pct": growth(sp["copper_2025_mt"], sp["copper_2040_mt"], 15),
        "sp_china_growth_share_pct": round(
            100 * sp["china_growth_mt"] / (sp["copper_2040_mt"] - sp["copper_2025_mt"]), 2
        ),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    saved = read(HERE / "metalfutures.json")
    demand = saved["demand_kt"]
    prices = read_data(args.root, demand) if args.root else saved["unit_and_annual_prices"]
    result = compare(demand, prices)
    if args.print_json:
        print(json.dumps(result, indent=2))
        return
    if result != saved:
        raise ValueError("Forecast changed")
    print(
        "Six demand rows, 30 price forecasts and one manual comparison",
        "against both archives" if args.root else "from saved figures",
    )


if __name__ == "__main__":
    main()
