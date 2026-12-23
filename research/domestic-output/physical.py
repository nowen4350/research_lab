"""Compare physical production and gross vs domestic goods flows without valuations."""

import argparse
import hashlib
import json
from pathlib import Path

from domestic_output import HERE, opened

CODES = [
    "841191",
    "841370",
    "842951",
    "842952",
    "845710",
    "848210",
    "850153",
    "850231",
    "850423",
    "850440",
]
YEARS = range(2020, 2025)


def goods(rows, year, codes):
    index = {}
    for row in rows:
        key = row["cmdCode"], row["reporterCode"], row["flowCode"]
        if (
            key in index
            or row["refYear"] != year
            or row["partnerCode"] != 0
            or row["classificationCode"] != ("H5" if year < 2022 else "H6")
        ):
            raise ValueError("Unexpected trade key")
        index[key] = row
    expected = {
        (c, r, f) for c in codes for r, f in ((156, "X"), (842, "X"), (842, "DX"), (842, "RX"))
    }
    if not index or set(index) != expected:
        raise ValueError("Incomplete trade panel")
    return index


def observed(row, weight=False):
    value, flag = ("netWgt", "isNetWgtEstimated") if weight else ("qty", "isQtyEstimated")
    if row[flag] is not False or not row[value] or row[value] < 0:
        return None
    if weight:
        return row[value]
    if row["qtyUnitCode"] != 5 or int(row[value]) != row[value]:
        return None
    return int(row[value])


def split(total, domestic, foreign):
    if total != domestic + foreign:
        raise ValueError("Flows do not add")
    return [total, domestic, foreign, round(100 * foreign / total, 2)]


def statistics(panels):
    counts = {}
    weights = []
    for code in CODES:
        yearly = {}
        for year in YEARS:
            table = panels[year]
            cn = table[code, 156, "X"]
            us = [table[code, 842, f] for f in ("X", "DX", "RX")]
            if observed(cn, True) and observed(us[0], True):
                weights.append([code, year])
            values = [observed(row) for row in us]
            if None not in values:
                yearly[str(year)] = [observed(cn), *split(*values)]
        if yearly:
            counts[code] = yearly
    return {"item_counts_cn_x_us_x_dx_rx_rx_pct": counts, "paired_reported_weights": weights}


def run(root):
    files = json.loads((HERE / "physical-files.json").read_bytes())

    def read(name):
        raw = (root / "physical" / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != files[name]["sha256"]:
            raise ValueError("Changed input " + name)
        return json.loads(raw)["data"]

    chapters = goods(read("chapters.json"), 2024, ["84", "85"])
    if any(observed(r, True) for r in chapters.values()):
        raise ValueError("Revisit chapter weights")
    panels = {
        y: goods(read("desc.json" if y == 2024 else f"machines{y}.json"), y, CODES) for y in YEARS
    }
    result = statistics(panels)
    with opened(root / "source-cache", "minerals-v1", "minerals.sql") as db:
        rows = db.execute("""
            SELECT chapter,detail,country,raw,unit FROM base.minerals
            WHERE period='2024' AND statistics='Production' AND section LIKE 'World%'
              AND country IN ('China','United States')
              AND (chapter,detail) IN (('COPPER','Mine production'),
                ('COPPER','Refinery production'),('IRON AND STEEL','Raw steel'),
                ('ALUMINUM','Smelter production'),('CEMENT','Cement production'))
            ORDER BY chapter,detail,country
        """).fetchall()
    tonnes = {}
    for chapter, stage, country, value, unit in rows:
        scale = {"thousand metric tons": 1000, "million metric tons": 1000000}[unit]
        tonnes.setdefault(chapter + " " + stage, {})[country] = round(
            float(value.replace(",", "")) * scale
        )
    if len(rows) != 10 or len(tonnes) != 5 or any(len(v) != 2 for v in tonnes.values()):
        raise ValueError("Missing country or stage")
    result["production_tonnes_2024"] = tonnes
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    result = run(args.root)
    if args.show:
        print(json.dumps(result, indent=2))
    elif result != json.loads((HERE / "physical.json").read_bytes()):
        raise ValueError("Physical results changed")
    else:
        print("Reproduced 50 product-years and 10 production observations")
