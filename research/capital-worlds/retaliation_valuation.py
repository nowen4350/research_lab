"""Resolve coarse US values using national import items. Never called by a prediction."""

import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import xlrd
from pypdf import PdfReader
from retaliation_availability import supplement
from retaliation_data import CN, PRIVATE, digest, sha, write
from retaliation_inputs import LOCAL, TARIFF
from retaliation_lists import schedules
from retaliation_observations import urlhash
from retaliation_score import join, menu, rate
from trade_signal_data import US


def schedule24(folder, private=PRIVATE):
    """Validate all national item numbers, including those outside the tariff lists."""
    source = folder / "schedule24.pdf"
    text = (folder / "schedule24.html").read_text()
    if "2024年1月1日" not in text or "P020231229466979724205.pdf" not in text:
        raise ValueError("Wrong base-year schedule")
    key = digest([sha(Path(__file__)), sha(source)])
    out = private / key / "schedule24.json"
    receipt = out.with_suffix(".sha256")
    if receipt.exists():
        if sha(out) != receipt.read_text():
            raise ValueError("Schedule cache changed")
        keys = json.loads(out.read_bytes())
    else:
        pairs = [
            (int(n), c.replace(".", ""))
            for page in PdfReader(source).pages
            for n, c in re.findall(r"(?m)^ *(\d{1,4}) +(\d{4}\.\d{4})\b", page.extract_text())
        ]
        if [n for n, _ in pairs] != list(range(1, 8958)):
            raise ValueError("Nonsequential schedule")
        keys = [k for _, k in pairs]
        write(out, keys)
        receipt.write_text(sha(out))
    if len(keys) != len(set(keys)) or len(keys) != 8957:
        raise ValueError("Wrong national count")
    return set(keys)


def partial_address(items):
    return (
        "https://comtradeapi.un.org/public/v1/previewTariffline/C/A/HS?"
        "reporterCode=156&period=2024&cmdCode="
        + ",".join(sorted(items))
        + "&flowCode=M&partnerCode=840&includeDesc=true"
    )


def recover(items, raw, us_dollars, listed):
    """National lines use US=840. Standardized HS6 uses 842. Verify every subtotal."""
    rows = raw["data"]
    if raw.get("error") or not 0 < len(rows) == raw["count"] < 500:
        raise ValueError("Invalid tariff-line result")
    chosen = Counter()
    totals = Counter()
    for r in rows:
        key = r["cmdCode"]
        if not (
            key in items
            and r["typeCode"] == "C"
            and r["freqCode"] == "A"
            and r["reporterCode"] == CN
            and r["partnerCode"] == 840
            and r["partnerISO"] == "USA"
            and r["period"] == 2024
            and r["flowCode"] == "M"
            and r["classificationCode"] == "H6"
            and r["partner2Code"] == r["motCode"] == -1
            and r["customsCode"] == "-1"
            and r["primaryValue"] == r["cifvalue"] > 0
        ):
            raise ValueError("Wrong tariff-line dimensions")
        # Multiple records per item are normal. No month identifiers are exposed.
        value = Decimal(r["primaryValue"])
        totals[key[:6]] += value
        if key in listed:
            chosen[key[:6]] += value
    for k in {code[:6] for code in items}:
        if totals[k] != us_dollars.get(k, 0):
            raise ValueError("National and aggregate dollars disagree")
    return chosen


def broad_classes(root):
    sheet = xlrd.open_workbook(root / TARIFF / "exp.xls").sheet_by_name("expconcord17")
    g = defaultdict(set)
    for i in range(1, sheet.nrows):
        code, industry = sheet.cell_value(i, 0), sheet.cell_value(i, 7)
        if re.fullmatch(r"\d{10}", code):
            g[code[:6]].add(industry)
    manufacturing = {k for k, s in g.items() if all(re.fullmatch(r"3[123]\d{4}", i) for i in s)}
    vehicle = {
        k
        for k, s in g.items()
        if k.startswith("87") and "930000" in s and any(i.startswith("33") for i in s)
    }
    return manufacturing, vehicle


def line_values(root, records, maps, rates, data):
    info = supplement(root)
    folder = root / LOCAL
    prior = schedule24(folder)
    now = schedules(folder)[CN]
    items = maps["both"]
    partial = {k for k, v in items.items() if v["listed"] and not v["all"]}
    terms = {i for i in now if i[:6] in partial}
    if len(terms) != 40 or len(partial) != 12 or terms != {i for i in prior if i[:6] in partial}:
        raise ValueError("Changed partial items")
    if urlhash(partial_address(terms)) != info["china-partial.json"]["query_sha256"]:
        raise ValueError("Wrong national sample")
    raw = json.loads((folder / "china-partial.json").read_bytes(), parse_float=Decimal)
    listed = set.union(*rates.values())
    touched = {i[:6] for i in listed}
    if {k[:6] for k in prior} != {k[:6] for k in now}:
        raise ValueError("Changed nomenclature")
    changes = {k[:6] for k in now ^ prior} & touched
    if len(changes) != 1 or changes & partial:
        raise ValueError("Changed scope")
    all_us = {
        k: Decimal(data[CN, 2024, k, US]["primaryValue"])
        for k in touched
        if (CN, 2024, k, US) in data
    }
    selected = recover(terms, raw, all_us, listed)
    values = {k: (selected[k] if k in partial else usd) for k, usd in all_us.items()}
    rows = join(records, maps, "both")
    made, vehicles = broad_classes(root)
    sets = {
        "main": {r["hs"] for r in menu(rows, "both")},
        "physical": {r["hs"] for r in menu(rows, "both", strict=True)},
        "stable": {r["hs"] for r in rows},
        "mixed_vehicle": vehicles & {r["hs"] for r in rows if r["kind"] == "other"},
        "multi_industry_manufacturing": made & {r["hs"] for r in rows if r["kind"] == "other"},
        **{
            kind: {r["hs"] for r in rows if r["kind"] == kind}
            for kind in ("made", "farm", "mine", "other")
        },
    }
    result = {
        "groups": len(partial),
        "items": len(terms),
        "records": len(raw["data"]),
        "with_us": len(partial & all_us.keys()),
        "partial_total": round(sum(all_us[k] for k in partial if k in all_us)),
        "partial_selected": round(sum(selected.values())),
        "changed_full": len(changes),
        "changed_full_usd": round(sum(values.get(k, 0) for k in changes)),
    }
    for case in ("feb", "mar", "both"):
        chosen = {k for k, v in maps[case].items() if v["listed"]}
        present = chosen & all_us.keys()
        total = sum(values[k] for k in present)

        def dollars(keys, present=present):
            return round(sum(values[k] for k in present & keys))

        out = {
            "total": round(total),
            "groups_with_us": len(present),
            "positive": sum(values[k] > 0 for k in present),
            "largest": round(max(values[k] for k in present)),
            "main_share": rate(dollars(sets["main"]), round(total)),
            "physical_share": rate(dollars(sets["physical"]), round(total)),
            "usd": {name: dollars(keys) for name, keys in sets.items()},
        }
        if (
            sum(out["usd"][key] for key in ("made", "farm", "mine", "other"))
            != out["usd"]["stable"]
        ):
            raise ValueError("Class coverage")
        result[case] = out
    return result
