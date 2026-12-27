"""A landing, quarterly imbalance and conditional attribution. Working units kg."""

import argparse
import csv
import json
import logging
import re
from collections import Counter
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

from copper import check_sources

from data.evidence import normalized, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "cargo-evidence.json"
TARGET = HERE / "cargo.json"

# Record relationships, not an inferred country of manufacture. Stakes are in bp.
# Eligibility is a named screen. Do not traverse purchase or trading links as equity.
EQUITY = (
    ("CMOC", "TFM", 8000, "mines.html"),
    ("CMOC", "CMOC KISANFU", 7125, "mines.html"),
    ("China Nonferrous", "S M DEZIWA", 5100, "country.pdf:16"),
    ("Zijin", "COMMUS", 6700, "zijin.pdf:79"),
    ("Chengtun", "BMS", 4500, "mid-stock.pdf:151"),
    ("Chengtun", "KALONGWE", 9500, "mid-stock.pdf:151"),
    ("Chengtun", "CCR", 10000, "mid-stock.pdf:150"),
)
CONSORTIUM = (("Sicomines Chinese consortium", "SCM", 6800, "country.pdf:16"),)
CONTROL = (("Chengtun", "BMS", "sept.pdf:1"),)
BUYER = (
    ("HK Kelixin", "BMS", "official-h1.pdf:34"),
    ("Hongkong Xu Chen", "KALONGWE", "official-h1.pdf:36"),
)
# The 2026 direct purchase claim and the reported shipment are different events.
RIGHT = ("Gecamines", "TFM", 100000000, "contract.html")
ALIAS = {"Brother Mining": "BMS", "Kalongwe Mining": "KALONGWE", "Chengtun Mining": "Chengtun"}
PAIR = ["KCC", "MUMI"]
LARGE = {"BMS", "TFM", "CMOC KISANFU", "COMMUS", "SCM", "S M DEZIWA", "KAIPENG", "KCC", "METALKOL"}


def sponsored(equity=EQUITY, control=CONTROL):
    names = {f for _, f, p, _ in equity if p > 5000}
    return names | {f for _, f, _ in control}


def screen(brands, direct=False, majority=False):
    firms = sponsored(control=() if majority else CONTROL)
    if direct:
        firms.add("Chengtun")
    return sum(v for k, v in brands.items() if ALIAS.get(k) in firms)


def kg(number):
    scaled = Decimal(number) * 1000
    if scaled < 0 or scaled != int(scaled):
        raise ValueError("Expected nonnegative whole kg")
    return int(scaled)


def landing(rows):
    seen = set()
    brands = Counter()
    packages = 0
    for row in rows:
        if not row["bill"] or row["bill"] in seen:
            raise ValueError("Duplicate or missing bill")
        seen.add(row["bill"])
        if [row[k] for k in ("date", "listed_country", "material_origin", "hs")] != [
            "2026-12-09",
            "Angola",
            "DRC",
            "740311",
        ]:
            raise ValueError("Check date, country roles and HS")
        qty = kg(row["gross_mt"])
        if not qty or qty != int(row["gross_kg"]) or int(row["bundles"]) < 1:
            raise ValueError("Check shipment weights or packages")
        brands[row["brand"]] += qty
        packages += int(row["bundles"])
    if not seen:
        raise ValueError("Missing bills")
    return {"bills": len(seen), "gross_by_brand": dict(brands), "bundles": packages}


def bound(receipts, exports, lag=0, carry=0):
    """Monthly prefix bound, earliest maximizer and end-only bound."""
    if not receipts or len(receipts) != len(exports) or min(*receipts, *exports, lag, carry) < 0:
        raise ValueError("Need matched periods and nonnegative quantities")
    supply = list(accumulate(exports, initial=carry))
    gaps = [
        used - supply[max(j - lag, 0)] for j, used in enumerate(accumulate(receipts, initial=0))
    ]
    amount = max(0, *gaps)
    return [amount, gaps.index(amount) if amount else 0, max(0, gaps[-1])]


def comtrade(path, reporter, period, flow="M"):
    records = read(path)["data"]
    out = {}
    for x in records:
        p = x["partnerCode"]
        if p in out or (
            x["period"],
            x["reporterCode"],
            x["flowCode"],
            x["cmdCode"],
            x["customsCode"],
            x["motCode"],
            x["partner2Code"],
        ) != (str(period), reporter, flow, "740311", "C00", 0, 0):
            raise ValueError("Check Comtrade dimensions")
        if x["isNetWgtEstimated"] != (flow == "X"):
            raise ValueError("Weight flag changed")
        weight = x["netWgt"]
        if (
            p
            and flow == "M"
            and (
                not x["isReported"]
                or x["isAggregate"]
                or weight is None
                or weight != int(weight)
                or x["qtyUnitAbbr"] != "kg"
                or weight != x["qty"]
            )
        ):
            raise ValueError("Unexpected bilateral import weight")
        out[p] = round(weight) if weight is not None else None
    if not out:
        raise ValueError("No trade rows")
    return out


def rows_of(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def exports_25(r):
    rows = rows_of(r / "firm-exports.csv") + rows_of(r / "metalkol.csv")
    monthly = {}
    annual = {}
    for row in rows:
        name = row.pop("firm")
        year = kg(row.pop("year"))
        if (
            len(row) != 12
            or name in monthly
            or [i for i, v in enumerate(row.values()) if not v] != ([0] if name == "TFM" else [])
        ):
            raise ValueError("Check monthly export coverage")
        series = [kg(v or "0") for v in row.values()]
        if abs(year - sum(series)) > (9821560 if name == "TFM" else 20):
            raise ValueError("Check annual vs monthly export totals")
        monthly[name] = series
        annual[name] = year
    amounts = Counter()
    rows = rows_of(r / "annual-screen.csv")
    for row in rows:
        amounts[row["firm"]] += kg(row["year"])
    total = annual.pop("EXPORT CATHODE CUIVRE")
    if any(amounts[k] != v for k, v in annual.items()):
        raise ValueError("Disagreement between annual and monthly transcriptions")
    large = {k for k, v in amounts.items() if v * 50 >= total}
    if large != LARGE or len(rows) != 59 or abs(sum(amounts.values()) - total) > 30:
        raise ValueError("Recheck the large exporter roster")

    def pool(names):
        return [sum(monthly[name][i] for name in names) for i in range(12)]

    group = sponsored(EQUITY + CONSORTIUM)

    def subtotal(names):
        return sum(amounts[k] for k in names)

    return {
        "rows": len(rows),
        "names": len(amounts),
        "national": total,
        "sum_rows": sum(amounts.values()),
        "large": subtotal(large),
        "large_tagged": subtotal(group & large),
        "tagged": subtotal(group),
        "bms": amounts["BMS"],
        "scm": amounts["SCM"],
        "kaipeng": amounts["KAIPENG"],
        "pair_annual": subtotal(PAIR),
        "tfm_missing": annual["TFM"] - sum(monthly["TFM"]),
        "pools": {
            "Glencore pair": pool(PAIR),
            "pair plus Metalkol": pool([*PAIR, "METALKOL"]),
            "two CMOC ventures": pool(["TFM", "CMOC KISANFU"]),
            "three Chengtun names": pool(["BMS", "KALONGWE", "CCR"]),
        },
    }


def first_half(path):
    from pypdf import PdfReader

    page = normalized(PdfReader(path).pages[14].extract_text())

    def series(name):
        p = page.split(" " + name + " ", 1)[1]
        fields = re.findall(r"([\d ]+,\d\d)", p)[:7]
        values = [kg(x.replace(" ", "").replace(",", ".")) for x in fields]
        if len(values) != 7 or abs(sum(values[:-1]) - values[-1]) > 10:
            raise ValueError("Check first half table")
        return values

    a, b, brother = map(series, ["kcc", "mumi", "bms"])
    return {
        "pair": [s + t for s, t in zip(a[:-1], b[:-1], strict=True)],
        "half_total": a[-1] + b[-1],
        "bms": brother[-1],
    }


def facts(root):
    check_sources(root, LEDGER, "cu-firm")
    r = root / "cu-firm" / "work"
    us = comtrade(r / "us25.json", 842, 2025)
    cn = comtrade(r / "cn25dr.json", 156, 2025)
    cd = comtrade(r / "dr-world.json", 180, 2025, "X")
    months = [
        comtrade(r / f"c{period}.json", 842, period)
        for period in (*range(202501, 202513), *range(202601, 202611))
    ]
    missing = [i + 1 for i, row in enumerate(months) if 180 not in row]
    weights = [row.get(180, 0) for row in months]
    if missing != [11] or sum(weights[:12]) != us[180]:
        raise ValueError("Unresolved monthly residual")
    return {
        "trade": {
            "us": us[180],
            "us_from_china": us[156],
            "us_world": us[0],
            "cn": cn[180],
            "cd_cn": cd[156],
            "cd_us": cd.get(842),
            "cd_partners": len(cd) - 1,
            "cd_world": cd[0],
            "monthly_residual": missing,
            "receipts_2025": weights[:12],
            "receipts_h1_2026": weights[12:18],
            "october_ytd_2026": sum(weights[12:]),
        },
        "export": exports_25(r),
        "h1": first_half(r / "official-h1.pdf"),
        "arrival": landing(rows_of(r / "arrival-records.csv")),
    }


def result(inputs):
    trade = inputs["trade"]
    x = inputs["export"]
    brands = inputs["arrival"]["gross_by_brand"]
    base = trade["receipts_2025"]
    late = trade["receipts_h1_2026"]
    pair = x["pools"]["Glencore pair"]
    tests = {k: (base, v) for k, v in x["pools"].items()}
    tests["H1 next year"] = (late, inputs["h1"]["pair"])
    tests["continuous"] = (base + late, pair + inputs["h1"]["pair"])
    matches = {k: [bound(*v, lag) for lag in range(3)] for k, v in tests.items()}
    sample = matches["Glencore pair"]
    strict = screen(brands, majority=True)
    expanded = screen(brands)
    stress = {
        "large only": x["large_tagged"],
        "plus two smaller affiliates": x["tagged"],
        "lose consortium": x["tagged"] - x["scm"],
        "lose nonmajority": x["tagged"] - x["bms"],
        "allow Kaipeng country label": x["tagged"] + x["kaipeng"],
    }
    mass = sum(brands.values())
    certs = {
        "receipts": list(accumulate(base)),
        "pair": list(accumulate(pair)),
        "trio": list(accumulate(x["pools"]["pair plus Metalkol"])),
        "cmoc": list(accumulate(x["pools"]["two CMOC ventures"])),
        "prefix": [
            sum(base[:8]),
            sum(pair[:8]),
            sum(pair[:7]),
            sum(pair[:6]),
            sum(base),
            sum(pair),
        ],
        "reserve": [v[0] for v in sample],
        "next": [
            sum(late[:3]),
            sum(inputs["h1"]["pair"][:3]),
            sum(late),
            sum(inputs["h1"]["pair"]),
        ],
        "landing": [mass, strict, expanded, expanded - strict],
        "threshold": [x["national"], x["tagged"], x["kaipeng"], x["bms"]],
    }
    return {
        "inputs": inputs,
        "certificates": certs,
        "rights": {
            "equity_bp": [list(e) for e in EQUITY + CONSORTIUM],
            "control": [list(e) for e in CONTROL],
            "historical_buyers": [list(e) for e in BUYER],
            "purchase_2026_kg": list(RIGHT),
        },
        "cumulative_pair": [list(accumulate(t)) for t in (base, pair, late, inputs["h1"]["pair"])],
        "gaps": {
            "columns": ["outside_or_opening_kg", "peak_month", "year_or_period_end_only_kg"],
            "months_lag": [0, 1, 2],
            "cases": matches,
        },
        "screen_kg": stress,
        "arrival_screen_kg": {
            "subsidiaries_majority": strict,
            "subsidiaries_reported_control": expanded,
            "parent_brand_majority": screen(brands, True, True),
            "parent_brand_reported_control": screen(brands, True),
        },
        "us_jan_oct_2025": sum(base[:10]),
        "bms_export_minus_production_kg": inputs["h1"]["bms"] - 58681500,
        "mirror_difference_kg": trade["cd_cn"] - trade["cn"],
    }


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--root", type=Path)
    action.add_argument("--check", action="store_true")
    action.add_argument("--build", type=Path)
    opts = parser.parse_args()
    root = opts.root or opts.build
    record = result(facts(root) if root else read(TARGET)["inputs"])
    if opts.build:
        TARGET.write_text(json.dumps(record, indent=2) + "\n")
    elif read(TARGET) != record:
        raise ValueError("Recheck the export, rights and arrival links")
    print(record["certificates"])
