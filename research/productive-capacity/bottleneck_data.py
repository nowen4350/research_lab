"""Training requirements, domestic food accounts and constant-technology cost comparisons."""

import csv
import hashlib
import io
from collections import defaultdict
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from openpyxl import load_workbook

from data import marts
from data.collections.cache import attach, database, verified_files
from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
LOCK = HERE.parents[1] / "data/collections/production-v1.json"
OCCUPATIONS = (
    "35-3023.00",
    "53-7064.00",
    "51-9111.00",
    "51-9198.00",
    "51-2092.00",
    "51-9061.00",
    "51-9161.00",
    "49-9041.00",
)
ACCOUNTS = (
    "Food at limited-service restaurants",
    "Food at full-service restaurants",
    "Food at home",
)
UNIT = "Cents per domestic food dollar"
INDUSTRIES = (
    "311410",
    "311615",
    "334413",
    "336111",
    "445000",
    "511200",
    "518200",
    "541511",
    "722110",
    "722211",
)


def verify(root, ledger):
    count = 0
    if not ledger:
        raise ValueError("No source files")
    for name, record in ledger.items():
        path = root / name
        with path.open("rb") as f:
            if (
                path.stat().st_size != record["bytes"]
                or hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]
            ):
                raise ValueError(f"Changed input {name}")
        if "checks" in record:
            anchors(path, record, compact=True)
            count += len(record["checks"])
    if not count:
        raise ValueError("No passages verified")
    return count


def read_table(db, name):
    path = f"db_31_1_csv/{name}.csv"
    with db.open(path) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def training(path):
    groups = defaultdict(list)
    with ZipFile(path) as data:
        bins = {
            (d["Scale ID"], int(d["Category"])): d["Category Description"]
            for d in read_table(data, "training_and_experience_categories")
        }
        if (
            bins["RW", 1] != "None"
            or "demonstration" not in bins["OJ", 1]
            or not all(
                bins[s, i].endswith(t)
                for s in ("OJ", "PT")
                for i, t in [(2, "1 month"), (3, "3 months"), (4, "6 months")]
            )
        ):
            raise ValueError("Training thresholds changed")
        for d in read_table(data, "training_and_experience"):
            groups[d["O*NET-SOC Code"], d["Scale ID"]].append(d)
    out = {}
    for code in OCCUPATIONS:
        d = groups[code, "OJ"][0]
        rec = {"occupation": d["Title"], "date": d["Date"]}
        for s, count in [("OJ", 9), ("PT", 9), ("RW", 11)]:
            rows = sorted(groups[code, s], key=lambda x: int(x["Category"]))
            n = {x["N"] for x in rows}
            if (
                len(n) != 1
                or [int(x["Category"]) for x in rows] != list(range(1, count + 1))
                or any(x["Domain Source"] != "Incumbent" or x["Date"] != d["Date"] for x in rows)
                or abs(sum(float(x["Data Value"]) for x in rows) - 100) > 0.06
            ):
                raise ValueError(f"Revisit {code} {s}")
            rec["n_" + s] = int(n.pop())
            cutoffs = [1] if s == "RW" else [2, 3, 4]
            if any(x["Recommend Suppress"] != "N" for x in rows[: max(cutoffs)]):
                raise ValueError("Do not report a flagged response")
            rec[s] = [round(sum(float(x["Data Value"]) for x in rows[:k]), 2) for k in cutoffs]
        out[code] = rec
    return out


def food_rows(rows):
    result = {}
    for d in rows:
        if (
            str(d["Year"]) != "2025"
            or d["Type"] != "Food"
            or d["Unit"] != UNIT
            or d["AccountName"] not in ACCOUNTS
        ):
            continue
        key = (d["AccountName"], d["Series"], d["CategoryName"], d["ValueTypeDesc"])
        if key in result:
            raise ValueError("More than one value per series and account")
        result[key] = float(d["Value"])
    return result


def food(root):
    with ZipFile(root / "ers.zip") as archive, archive.open("food-dollar-nominal.csv") as raw:
        values = food_rows(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")))
    book = load_workbook(root / "ers25.xlsx", read_only=True, data_only=True)
    try:
        rows = book["Data"].iter_rows(min_row=2, values_only=True)
        header = next(rows)
        check = food_rows(dict(zip(header, row, strict=True)) for row in rows if row[0] == 2025)
    finally:
        book.close()
    if len(values) != 77 * len(ACCOUNTS) or values != check:
        raise ValueError("Different coverage or vintage in the food accounts")
    result = {}
    for name in ACCOUNTS:
        labor = {
            c: v
            for (a, s, c, t), v in values.items()
            if a == name and s == "Industry group by primary factor" and t == "Salary and benefits"
        }
        all_pay = values[name, "Primary factor bill", "Industry group total", "Salary and benefits"]
        farm = values[name, "Marketing bill", "Farm share", "Total"]
        if (
            len(labor) != 13
            or abs(sum(labor.values()) - all_pay) > 0.4
            or abs(farm + values[name, "Marketing bill", "Marketing share", "Total"] - 100) > 0.1
        ):
            raise ValueError("Food-dollar components fail to reconcile")
        result[name] = {"farm": farm, "all_pay": all_pay, "pay_by_industry": labor}
    return result


def production(folder):
    """Use the existing read-only collection and its release-aware recipe."""
    lock = read(LOCK)
    database(folder, lock, verified_files(folder, lock))
    with marts.connect() as db:
        attach(db, folder, lock)
        db.execute("SET enable_external_access=false")
        db.execute("SET lock_configuration=true")
        rows = db.execute((HERE / "free_build.sql").read_text()).fetchall()
        earlier = db.execute((HERE / "cost.sql").read_text()).fetchall()
    table = {
        (key, source): (title, direct, embodied) for key, title, source, direct, embodied in rows
    }
    if len(table) != 804 or len(rows) != 804 or len(earlier) != 6:
        raise ValueError("Missing sector exposure")
    for industry, _, direct, _, _, full in earlier:
        _, d, e = table[industry, "software"]
        if (
            (d is None) != (direct is None)
            or (d is not None and abs(d - direct) > 0.000501)
            or abs(e - full) > 0.000501
        ):
            raise ValueError("Changed prior comparison")
    results = {}
    for source in ("software", "hosting"):
        section = [(d, e) for (_, s), (_, d, e) in table.items() if s == source]
        if len(section) != 402 or any(e is None or not (0 <= e <= 10000) for _, e in section):
            raise ValueError("Incomplete total requirements")
        selection = {}
        for industry in INDUSTRIES:
            name, d, e = table[industry, source]
            selection[industry] = {
                "title": name,
                "direct_bp": None if d is None else round(d, 3),
                "embodied_bp": round(e, 3),
            }
        results[source] = {
            "complete_direct": sum(d is not None for d, _ in section),
            "complete_embodied": len(section),
            "median_embodied_bp": round(median(e for _, e in section), 3),
            "under_1pct": sum(e < 100 for _, e in section),
            "selected": selection,
        }
    return results
