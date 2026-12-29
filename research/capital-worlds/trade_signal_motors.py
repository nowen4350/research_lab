"""Exploratory China policy reversal. Contrast monthly items with annual BACI mass."""

import argparse
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

from pypdf import PdfReader
from tariff_inputs import bridge, china
from trade_signal import compare
from trade_signal_data import HERE, PRIVATE, inputs, sha

RESULTS = HERE / "trade_signal_motors_results.json"
LEDGER = HERE / "trade_signal_motors_inputs.json"
ORIGINAL = ("exp.xls", "baci.zip", "jun18.html", "aug18.html", "jul.pdf", "aug.pdf", "dec.html")
CODES = ("870323", "870324")
YEARS = (2018, 2019)
PROBES = ("2017-870323.json", "201710-870323.json")
MFN = "P020180522506508786661.pdf"
SUSPEND = {
    "P020181214637069015673.pdf": 28,
    "P020181214637069345788.pdf": 116,
    "P020181214637070062288.pdf": 67,
}


def policy(root, case):
    """Check all national lines in both groups and the crosswalk to the earlier menu."""
    notices = {
        case / "t20180522_2903728.htm": ("自2018年7月1日起", MFN),
        root / "jun18.html": ("加征25%", "545项", "2018年7月6日"),
        root / "aug18.html": ("自2018年8月23日12时01分起",),
        case / "t20181214_3093439.htm": ("从2019年1月1日起至2019年3月31日", *SUSPEND),
        case / "t20190331_3209704.htm": ("从2019年4月1日起", "继续暂停加征关税"),
        root / "dec.html": ("自2019年12月15日", "汽车及零部件恢复加征关税", "继续暂停征收"),
    }
    for doc, markers in notices.items():
        text = doc.read_text()
        if any(x not in text for x in markers):
            raise ValueError("Policy timing", doc.name)

    def group(file, count):
        return {k for k in china(file, count) if k[:6] in CODES}

    all_lines = group(case / MFN, 218)
    content = "\n".join(p.extract_text() for p in PdfReader(case / MFN).pages)
    cut = set(re.findall(r"(?m)^\d+ (87032[34]\d\d).*? 25 15 *$", content))
    jul, aug = group(root / "jul.pdf", 545), group(root / "aug.pdf", 333)
    one, two, three = (group(case / name, n) for name, n in SUSPEND.items())
    if (
        not cut == all_lines == jul | aug
        or jul & aug
        or jul != one
        or aug != two
        or three
        or (len(jul), len(aug)) != (9, 11)
        or set(CODES).intersection(bridge(root))
    ):
        raise ValueError("National lines or manufacturing mapping changed")
    return {"mfn_cut": len(cut), "july": len(jul), "august": len(aug), "paused": len(one | two)}


class Flows(NamedTuple):
    us: int
    outside: int


def combine(rows):
    a, b = zip(*rows, strict=True)
    return Flows(sum(a), sum(b))


def change(before, after):
    u = after.us - before.us
    a = after.outside - before.outside
    if before.us <= 0 or before.outside <= 0:
        raise ValueError("Empty comparison")
    return {
        "us": u,
        "outside": a,
        "both": u + a,
        "us_pct": round(100 * u / before.us, 2),
        "outside_pct": round(100 * a / before.outside, 2),
    }


def quantities(obj, period, code):
    """Use unflagged item quantities only. Keep World aggregation explicit."""
    if obj["error"] or obj["count"] != 2 or len(obj["data"]) != 2:
        raise ValueError("Not a single World and US pair")
    required = {
        "period": period,
        "cmdCode": code,
        "reporterCode": 156,
        "partner2Code": 0,
        "typeCode": "C",
        "freqCode": "A" if len(period) == 4 else "M",
        "classificationCode": "H5",
        "isOriginalClassification": True,
        "aggrLevel": 6,
        "flowCode": "M",
        "customsCode": "C00",
        "motCode": 0,
        "qtyUnitCode": 5,
        "qtyUnitAbbr": "u",
    }
    obs = {}
    for r in obj["data"]:
        if any(r[k] != v for k, v in required.items()):
            raise ValueError("Scope changed")
        i, q = r["partnerCode"], r["qty"]
        if i not in (0, 842) or i in obs:
            raise ValueError("Partner changed")
        if r["isQtyEstimated"] is not False:
            if r["isQtyEstimated"] is not True:
                raise ValueError("Missing estimation flag")
            q = None
        elif (
            type(q) not in (int, float)
            or q <= 0
            or int(q) != q
            or r["altQtyUnitAbbr"] != "u"
            or r["altQty"] != q
            or r["isAltQtyEstimated"] is not False
        ):
            raise ValueError("Invalid item count")
        obs[i] = q
    if None in obs.values():
        return None
    if obs[842] > obs[0]:
        raise ValueError("US exceeds World")
    return Flows(int(obs[842]), int(obs[0] - obs[842]))


def items(case):
    probes = set(PROBES)
    required = {
        f"{period}-{k}.json"
        for y in YEARS
        for period in [str(y), *(f"{y}{m:02}" for m in range(1, 13))]
        for k in CODES
    }
    files = json.loads(LEDGER.read_text())["documents"]
    policy_sources = {
        "t20180522_2903728.htm",
        MFN,
        "t20181214_3093439.htm",
        *SUSPEND,
        "t20190331_3209704.htm",
    }
    if set(files) != required | probes | policy_sources:
        raise ValueError("Unexpected periods")
    counts, rows = Counter(), {}
    for name, record in files.items():
        path = case / name
        if path.stat().st_size != record["bytes"] or sha(path) != record["sha256"]:
            raise ValueError("Input drift", name)
        if not name.endswith(".json"):
            continue
        period, k = path.stem.split("-")
        obj = json.loads(path.read_bytes())
        flow = quantities(obj, period, k)
        if name in probes:
            if flow is not None:
                raise ValueError("2017 coverage probe changed")
            counts["excluded_pairs"] += 1
            continue
        if flow is None:
            raise ValueError("Estimated count inside chosen window")
        rows[period, k] = flow
        counts["used_rows"] += 2
        for r in obj["data"]:
            if r["isReported"] != (r["partnerCode"] == 842) or r["isAggregate"] != (
                r["partnerCode"] == 0
            ):
                raise ValueError("World and US reporting status")
            counts["estimated_weights_" + period[:4]] += int(r["isNetWgtEstimated"])
            counts["reported"] += int(r["isReported"])
            counts["aggregated"] += int(r["isAggregate"])
    totals, by_quarter = {}, {}
    for y in YEARS:
        totals[y] = combine(rows[str(y), k] for k in CODES)
        for k in CODES:
            monthly = combine(rows[f"{y}{m:02}", k] for m in range(1, 13))
            official = rows[str(y), k]
            counts["annual_cells"] += 2
            for a, b in zip(monthly, official, strict=True):
                counts["exact_annual"] += int(a == b)
                counts["absolute_revision_items"] += abs(a - b)
        for q in range(1, 5):
            months = range(3 * q - 2, 3 * q + 1)
            by_quarter[y, q] = combine(rows[f"{y}{m:02}", k] for m in months for k in CODES)
    return {
        "coverage": dict(counts),
        "annual": change(totals[2018], totals[2019]),
        "same_quarter": {
            str(q): change(by_quarter[2018, q], by_quarter[2019, q]) for q in range(1, 5)
        },
        "q1_to_q4": {str(y): change(by_quarter[y, 1], by_quarter[y, 4]) for y in YEARS},
        "pause": change(by_quarter[2018, 4], by_quarter[2019, 1]),
    }


def check(obj):
    c = obj["coverage"]
    if (
        c["used_rows"] != 104
        or c["excluded_pairs"] != 2
        or c["reported"] != 52
        or c["aggregated"] != 52
        or c["exact_annual"] != c["annual_cells"]
        or c["annual_cells"] != 8
        or c["absolute_revision_items"] != 0
        or obj["national_lines"] != {"mfn_cut": 20, "july": 9, "august": 11, "paused": 20}
    ):
        raise ValueError("Unexpected item coverage")
    for key in ("us", "outside", "both"):
        net = sum(q[key] for q in obj["same_quarter"].values())
        if net != obj["annual"][key]:
            raise ValueError("Annual discrepancy")
    for changes in [
        obj["annual"],
        obj["pause"],
        *obj["same_quarter"].values(),
        *obj["q1_to_q4"].values(),
        *obj["baci"]["known_kg_change"].values(),
    ]:
        if changes["both"] != changes["us"] + changes["outside"]:
            raise ValueError("Inconsistent change")
    print("China vehicle groups", obj["coverage"], obj["annual"])


def weights(root):
    """Independent archive pass outside the fixed menu. All missing routes remain explicit."""
    coverage, levels = {}, {}
    selected = {k.encode() for k in CODES}
    with ZipFile(root / "baci.zip") as z:
        for y in (2017, *YEARS):
            seen, kg, unknown, total, missing = set(), [0, 0], 0, 0, 0
            with z.open(f"BACI_HS17_Y{y}_V202601.csv") as f:
                if f.readline().strip() != b"t,i,j,k,v,q":
                    raise ValueError("BACI header")
                for line in f:
                    if b",156,87032" not in line:
                        continue
                    year, i, j, k, value, q = line.rstrip().split(b",")
                    if k not in selected or j != b"156":
                        continue
                    if int(year) != y or (k, i) in seen:
                        raise ValueError("BACI year or route")
                    seen.add((k, i))
                    dollars = int(1000 * Decimal(value.decode()))
                    if i != b"842":
                        total += dollars
                    if q in (b"", b"NA"):
                        if i == b"842":
                            raise ValueError("US mass unavailable")
                        missing += dollars
                        unknown += 1
                        continue
                    amount = Decimal(q.decode()) * 1000
                    if amount <= 0 or amount != int(amount):
                        raise ValueError("BACI precision")
                    kg[int(i != b"842")] += int(amount)
            if not all((k, b"842") in seen for k in selected) or not total or not all(kg):
                raise ValueError("Empty BACI comparison")
            coverage[str(y)] = {
                "routes": len(seen),
                "unweighed": unknown,
                "unweighed_outside_value_fraction": round(missing / total, 8),
            }
            levels[y] = Flows(*kg)
    return {
        "coverage": coverage,
        "known_kg_change": {str(y): change(levels[y - 1], levels[y]) for y in YEARS},
    }


def run(root=None, case=None, draft=False):
    if root and case:
        inputs(root, ORIGINAL)
        obj = {"national_lines": policy(root, case), **items(case), "baci": weights(root)}
    elif root or case or draft:
        raise ValueError("Both archive roots are required")
    else:
        obj = json.loads(RESULTS.read_text())
    check(obj)
    compare(RESULTS, obj, draft)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Read-only tariff-test/v1 directory")
    parser.add_argument("--case", type=Path, help=f"Private vehicle inputs in {PRIVATE}/motors")
    parser.add_argument("--draft", action="store_true", help="Write aggregates privately")
    args = parser.parse_args()
    run(args.root, args.case, args.draft)
