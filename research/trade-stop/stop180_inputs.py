"""Source boundaries for a six-month cessation of mainland Chinese goods exports."""

import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
# Coarse industry crosswalk, not an official exact concordance.
# Subtract the medicine row from chemical manufacturing only.
BRIDGE = {
    "C10-12": ("Food, beverages and tobacco", "311 312"),
    "C13-15": ("Textiles, apparel and leather", "313 314 315 316"),
    "C16": ("Wood products", "321"),
    "C17": ("Paper", "322"),
    "C18": ("Printing", "323"),
    "C19": ("Coke and refined petroleum", "324"),
    "C20": ("Chemicals excluding pharmaceuticals", "325 -3254"),
    "C21": ("Pharmaceuticals", "3254"),
    "C22": ("Rubber and plastics", "326"),
    "C23": ("Nonmetallic minerals", "327"),
    "C24": ("Basic metals", "331"),
    "C25": ("Fabricated metals", "332"),
    "C26": ("Computers, electronics and optics", "334"),
    "C27": ("Electrical equipment", "335"),
    "C28": ("Machinery", "333"),
    "C29": ("Motor vehicles and parts", "3361 3362 3363"),
    "C30": ("Other transport equipment", "3364 3365 3366 3369"),
    "C31_32": ("Furniture and other manufacturing", "337 339"),
}
GOODS = ["A01", "A02", "A03", "B", *BRIDGE]
WIOD = [s.replace("-1", "-C1").replace("_32", "_C32") for s in GOODS]
HORIZON = 180


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(root, group):
    sources = json.loads((HERE / "stop180-files.json").read_text())["documents"]
    selected = [k for k, v in sources.items() if group in v["checks_for"]]
    if not selected:
        raise ValueError(f"No files for {group}")
    for k in selected:
        path = root / k
        if path.stat().st_size != sources[k]["bytes"] or sha(path) != sources[k]["sha256"]:
            raise ValueError(f"Changed source {k}")
    return len(selected)


def materials(path, year):
    """Stock of materials only. No work in process, finished goods or value of shipments."""
    if year == 2022:
        table, industry, stock, flow = "EC2231BASIC", "NAICS2022", "INVMATE", "CSTMPRT"
    else:
        table, industry = "AIES31BASIC01", "NAICS2017"
        stock, flow = "INV_E_MAT_VAL", "EXPS_MAT_DVAL"
    with ZipFile(path) as f, f.open(f"{table}.dat") as data:
        rows = {}
        for row in csv.DictReader(io.TextIOWrapper(data, encoding="latin1"), delimiter="|"):
            if row.get("#GEO_ID", row.get("GEO_ID")) != "0100000US":
                continue
            code = row[industry]
            if code in rows or row["YEAR"] != str(year):
                raise ValueError(f"Check national observations at {code}")
            rows[code] = row
    if len(rows) != (630 if year == 2022 else 648):
        raise ValueError("National manufacturing count changed")

    def combine(expression, column):
        total = 0
        for term in expression.split():
            record = rows[term.lstrip("-")]
            value = record[column]
            if record[column + "_F"].strip() or not value.isdigit():
                raise ValueError(f"Suppressed or flagged {term} {column}")
            total += (-1 if term.startswith("-") else 1) * int(value)
        if total <= 0:
            raise ValueError(f"Invalid {expression} {column}")
        return total

    result = {}
    for sector, (name, expression) in BRIDGE.items():
        inv = combine(expression, stock)
        bought = combine(expression, flow)
        result[sector] = {
            "name": name,
            "naics": expression,
            "stock_thousands": inv,
            "purchases_thousands": bought,
            "cover_days": round(365 * inv / bought, 6),
        }
    for source, key in [(stock, "stock_thousands"), (flow, "purchases_thousands")]:
        # Classification differences and rounding can leave small discrepancies.
        if abs(sum(d[key] for d in result.values()) / int(rows["31-33"][source]) - 1) > 0.001:
            raise ValueError(f"Crosswalk fails aggregate reconciliation for {source}")
    return result


def survey(path):
    """Read ratings and inventory proxies from the published archive without running its code."""
    with ZipFile(path) as z:
        matrix = z.read("covid19inputoutput/results/0-IHS/IHS_Markit_results_compact.csv")
        data = list(csv.reader(matrix.decode().splitlines()))
        ons = z.read("covid19inputoutput/data/ons_table_ratio_inv_go.csv")
        cover = list(csv.DictReader(ons.decode().splitlines()))
    n = len(GOODS)
    if (
        data[0][1 : n + 1] != WIOD
        or [r[0] for r in data[1 : n + 1]] != WIOD
        or [r["wiod_code"] for r in cover[:n]] != WIOD
    ):
        raise ValueError("Check the industry order on both axes")
    marks = [[v for v in row[1 : n + 1]] for row in data[1 : n + 1]]
    counts = {x: sum(r.count(x) for r in marks) for x in ("1", "0.5", "0", "NA")}
    if counts != {"1": 111, "0.5": 50, "0": 322, "NA": 1}:
        raise ValueError("Check the analyst ratings")
    matrix = [[-1.0 if v == "NA" else float(v) for v in r] for r in marks]
    days = [float(r["invratio"]) for r in cover[:n]]
    if not all(0 < d < HORIZON for d in days):
        raise ValueError("Check input stock proxies")
    return matrix, days, counts
