"""Graduate plan denominators, occupational education responses and a training threshold."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SAVED = HERE / "doctoral.json"
CODES = (
    "15-1221",
    "15-1252",
    "15-2041",
    "17-2071",
    "19-2012",
    "19-2031",
    "19-2032",
    "19-3011",
    "25-1021",
)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def education(path):
    with ZipFile(path) as z:

        def rows(name):
            with z.open("db_31_1_csv/" + name + ".csv") as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))

        cats = {
            r["Category"]: r["Category Description"]
            for r in rows("education_categories")
            if r["Scale ID"] == "RL"
        }
        check(
            cats["11"] == "Doctoral Degree" and cats["12"] == "Post-Doctoral Training", "Categories"
        )
        groups = {k: {} for k in CODES}
        for row in rows("education"):
            code = row["O*NET-SOC Code"]
            if row["Scale ID"] != "RL" or not code.endswith(".00") or code[:-3] not in groups:
                continue
            group = groups[code[:-3]]
            check(row["Category"] not in group, code)
            group[row["Category"]] = row
    out = {}
    for k, group in groups.items():
        check(
            len(group) == 12
            and abs(sum(float(r["Data Value"]) for r in group.values()) - 100) < 0.1,
            k,
        )
        a, b = group["11"], group["12"]
        for key in ("Date", "Domain Source", "N", "Title"):
            check(a[key] == b[key], k)
        check(all(r["Recommend Suppress"] in ("N", "") for r in (a, b)), k)
        out[k] = dict(
            title=a["Title"],
            n=int(a["N"]),
            source=a["Domain Source"],
            date=a["Date"],
            doctoral=float(a["Data Value"]),
            postdoc=float(b["Data Value"]),
        )
    return out


def fields(base):
    from openpyxl import load_workbook

    def read(name):
        book = load_workbook(base / ("sed-" + name + ".xlsx"), read_only=True, data_only=True)
        result = list(book.active.values)
        book.close()
        check(result[0][0] == "Table " + name, name)
        return result

    duration, status, plan = map(read, ("1-12", "2-1", "2-6"))
    check(
        duration[3][-1] == 2025 and status[12][0] == status[20][0] == status[28][0] == 2025,
        "Vintage",
    )
    check(
        status[21][0].startswith("Definite commitment") and plan[5][0].startswith("U.S. definite"),
        "Denominators",
    )
    check(
        plan[53][0].startswith("Industry") and plan[89][0].startswith("Postdoctoral"), "Plan rows"
    )
    out = {}
    for i in range(17):
        field = duration[4 + 4 * i][0].strip()
        check(duration[7 + 4 * i][0].startswith("Since starting doctoral program"), field)
        col = i + 1
        header = 4 if i not in (0, 1, 12) else 3
        for table in (status, plan):
            check(table[header][col].strip() == field, f"{field} {table[header][col]}")
        cell = dict(
            years=duration[7 + 4 * i][-1],
            degrees=int(status[12][col]),
            status=int(status[20][col]),
            committed=status[28][col],
        )
        for year in [2023, 2024, 2025]:
            n = year - 2025
            check(all(plan[j + n][0] == year for j in [16, 28, 64, 100]), "Plan vintage")
            cell[str(year)] = dict(
                us=int(plan[16 + n][col]),
                job=plan[28 + n][col],
                business=plan[64 + n][col],
                postdoc=plan[100 + n][col],
            )
        out[field] = cell
    return out


def possible_count(n, percent):
    """Integer counts consistent with rounding a percentage to tenths. Keep both ties."""
    tenths = round(percent * 10)
    check(
        n > 0 and 0 <= percent <= 100 and abs(tenths - percent * 10) < 1e-8, "Expected one decimal"
    )
    low = max(0, (n * (2 * tenths - 1) + 1999) // 2000)
    high = min(n, n * (2 * tenths + 1) // 2000)
    check(low <= high, "No possible count")
    return low, high


def threshold(years=6, horizon=15, gap=0.5, access=0.75, rate=0.03, retain=1):
    """Premium per year, relative to a constant outside income of one. End-year payments."""
    check(
        years > 0
        and horizon > 0
        and gap >= 0
        and 0 < access <= 1
        and rate >= 0
        and 0 <= retain <= 1,
        "Terms",
    )
    v = 1 / (1 + rate)
    cost = sum(gap * v**t for t in range(1, years + 1))
    unit = access * sum(retain**j * v ** (years + 1 + j) for j in range(horizon))
    return cost / unit


def rebuild(root):
    ledger = json.loads((HERE / "doctoral-files.json").read_text())
    base = root / ledger["directory"]
    for name, item in ledger["documents"].items():
        with (base / name).open("rb") as f:
            check(hashlib.file_digest(f, "sha256").hexdigest() == item["sha256"], name)
    return {"occupations": education(base / "onet.zip"), "fields": fields(base)}


def report(data):
    check(len(data["fields"]) == 17 and len(data["occupations"]) == 9, "Coverage")
    for f, row in data["fields"].items():
        check(0 < row["status"] <= row["degrees"] and 0 <= row["committed"] <= 100, f)
        for y in ("2023", "2024", "2025"):
            p = row[y]
            check(
                0 <= p["business"] <= p["job"] <= 100
                and abs(p["job"] + p["postdoc"] - 100) <= 0.11,
                f,
            )
        p = row["2025"]
        print(f, row["years"], p["us"], p["business"], p["postdoc"])
        if f in ("Computer and information sciences", "Physical sciences"):
            for label in ("business", "postdoc"):
                print(
                    label, *(possible_count(row[y]["us"], row[y][label]) for y in ("2023", "2025"))
                )
    for k, r in data["occupations"].items():
        print(k, r["title"], round(r["doctoral"] + r["postdoc"], 2))
    for kwargs in ({}, {"retain": 0.8}, {"access": 1}, {"gap": 0.25}, {"rate": 0}):
        print(kwargs, round(threshold(**kwargs) * 100, 3))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.output and not args.root:
        cli.error("--root required for rebuild")
    data = rebuild(args.root) if args.root else json.loads(SAVED.read_text())
    report(data)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2) + "\n")
    elif args.root:
        check(data == json.loads(SAVED.read_text()), "Changed source cells")
        print("Matched 4 files, 17 field rows and 9 occupational distributions")
