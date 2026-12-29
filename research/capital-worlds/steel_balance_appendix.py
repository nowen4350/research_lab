"""Check the units in USITC 5745 appendix E against independent Census selections.

Value fields are solely comparison candidates for the published integers.
No value enters a weight, flow, coverage ratio or inventory calculation.
"""

import json
import re
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from zipfile import ZipFile

from steel_balance_after import GROUPS, ORIGINS
from steel_balance_census import (
    CONS,
    DATES,
    GEN,
    TIN_M,
    URL,
    WORLD,
    canon,
    date_label,
    reconcile,
    report_cells,
    requests,
)
from steel_balance_mill import KG_PER_ST
from steel_balance_sources import HERE, compact, number, require
from steel_balance_trade import MONTHS, zipname
from trade_forecast_data import check, month
from trade_forecast_forms_data import parse_line

SPLIT = "7210500000"
EXTRA = ("7212500000", "7225990090", "7226990180")
COUNTRIES = ("1", "5700", "5830", "4890")
CIF = "CIF Value (Cons) ($US)"
DUTY = "Calculated Duty($US)"
CUSTOMS = "Customs Value (Cons) ($US)"
MONEY = (CIF, DUTY, CUSTOMS)
DATES_26 = [d for d in DATES if d >= 202001]


def selection(folder):
    source, partners = requests(folder)
    check([partners[c] for c in COUNTRIES] == [WORLD, *ORIGINS], "Wrong case partner")
    result = {}
    for label, dates in [
        ("m1", DATES_26[:36]),
        ("m2", DATES_26[36:]),
        ("annual", range(2020, 2027)),
    ]:
        q = {
            **source["uto_i_2023.json"],
            "time": list(map(str, dates)),
            "countries": list(COUNTRIES),
            "commodities": [*TIN_M, *EXTRA],
        }
        result[label] = q
    return result, partners


def money_cells(doc, keys):
    """Exact corresponding physical rows must also be in the monetary control query."""
    check(
        doc["totalNodes"] == len(keys) == len(doc["data"])
        and doc["totalPages"] == 1
        and doc["totalRows"] == 9
        and doc["totalVerticalPages"] == 0
        and doc["message"] is None,
        "Audit dimensions",
    )
    monetary = {}
    for row in doc["data"]:
        k = tuple(sorted((n, v) for n, v in row.items() if n not in MONEY))
        check(k in keys, "Changed control dimensions")
        for field in MONEY:
            cell = keys[k] + (field,)
            check(
                cell not in monetary and re.fullmatch("[0-9]+", row.get(field, "")),
                "Missing or duplicate value",
            )
            monetary[cell] = int(row[field])
    return monetary


def read(folder):
    ledger = json.loads((HERE / "steel_balance_inputs.json").read_bytes())
    queries, names = selection(folder)
    quantities, control = {}, {}
    for label, req in queries.items():

        def packet(query, n):
            check(
                ledger["documents"][n][0] == URL
                and sha256(canon(query)).hexdigest() == ledger["post_sha256"][n],
                "Audit selection",
            )
            return json.loads((folder / n).read_bytes())

        check(len(set(req["commodities"])) == len(req["commodities"]) == 9, "Repeated code")
        raw = packet(req, "uto_26_" + label + ".json")
        q = report_cells(raw, req, names)
        stamps = {date_label(int(t)): int(t) for t in req["time"]}
        keys = {
            tuple(sorted((k, v) for k, v in r.items() if k not in (GEN, CONS))): (
                stamps[r["time_id"]],
                r["commodities_label"].split()[0],
                r["countries_label"],
            )
            for r in raw["data"]
        }
        check(len(keys) * 2 == len(q), "Audit row count")
        m = money_cells(
            packet({**req, "measures": list(MONEY)}, "uto_landed_" + label + ".json"), keys
        )
        if label == "annual":
            reconcile(quantities, q, DATES_26, [])
            reconcile(control, m, DATES_26, [])
            annual_rows = len(q) + len(m)
        else:
            check(
                quantities.keys().isdisjoint(q) and control.keys().isdisjoint(m), "Period overlap"
            )
            quantities.update(q)
            control.update(m)
    # Same Census source as in the revision exercise, with a different partner selection.
    original, names = requests(folder)
    ref = report_cells(
        json.loads((folder / "uto_i_annual.json").read_bytes()),
        original["uto_i_annual.json"],
        names,
    )
    check(
        {k: v for k, v in ref.items() if k[0] >= 2020 and k[2] in (WORLD, ORIGINS[0])}
        == {k: v for k, v in q.items() if k[1] in TIN_M and k[2] in (WORLD, ORIGINS[0])},
        "Same Census weights",
    )
    return quantities, control, annual_rows


def table(doc):
    t = doc(217)
    require(
        t,
        "Table E.1",
        "Quantity in short tons",
        "Subject sources Nonsubject sources All import sources",
        "accessed May 10, 2026",
        "imports for consumption data series",
    )
    listed = re.findall(r"\d{4}\.\d\d\.\d{4}", t)
    check(
        {c.replace(".", "") for c in listed} == set(TIN_M + EXTRA) - {SPLIT} and len(listed) == 8,
        "Appendix codes",
    )
    result = {}
    for row in t.splitlines():
        if not re.match(r"^20\d\d Q", row):
            continue
        y, q, *counts = compact(row).split()
        data = list(map(number, counts))
        i = len(result)
        check(int(y) == 2020 + i // 4 and q == f"Q{1 + i % 4}" and len(data) == 3, "Quarter order")
        check(abs(data[0] + data[1] - data[2]) <= 1, "Inconsistent components")
        result[int(y), int(q[1])] = data
    check(len(result) == 25, "Missing quarter")
    require(
        doc(39),
        "20.1 percent higher in 2024 than in 2021",
        "127.1 percent higher in 2025",
        "Derived from CR/PR at Table E.1.",
    )
    require(
        doc(93),
        "Subject sources: 96.3 percent",
        "Nonsubject sources: 93.9 percent",
        "All import sources: 94.4 percent",
    )
    return result


def grouped(rows):
    """Use world less named countries for the remaining origins."""
    by = Counter()
    for (t, code, origin, k), value in rows.items():
        y = t // 100
        q = (t % 100 + 2) // 3
        s = 2 if origin == WORLD else 0
        for g in (
            "linked",
            "eight" if code != SPLIT else "old_chromium",
            "standard" if code in TIN_M else "residual",
        ):
            by[y, q, s, g, k] += value
            by[y, q, 1, g, k] += value if s == 2 else -value
            if origin == "China":
                by[y, q, 3, g, k] += value
    check(all(v >= 0 for v in by.values()), "Country total exceeds world")
    return by


def audit(printed, physical, money):
    hits = {}
    total = 0
    annual = Counter()
    for (y, q), counts in printed.items():
        for i, value in enumerate(counts):
            k = y, q, i, "eight"
            linked = y, q, i, "linked"
            choices = {
                "short_tons": physical[*k, CONS] / KG_PER_ST,
                "short_tons_linked": physical[*linked, CONS] / KG_PER_ST,
                "short_tons_general": physical[*k, GEN] / KG_PER_ST,
                "metric_tons": F(physical[*k, CONS], 1000),
                "customs_thousand_usd": F(money[*k, CUSTOMS], 1000),
                "cif_thousand_usd": F(money[*k, CIF], 1000),
                "customs_plus_duty_thousand_usd": F(money[*k, CUSTOMS] + money[*k, DUTY], 1000),
                "cif_plus_duty_thousand_usd": F(money[*k, CIF] + money[*k, DUTY], 1000),
                "cif_plus_duty_linked_thousand_usd": F(
                    money[*linked, CIF] + money[*linked, DUTY], 1000
                ),
            }
            for name, x in choices.items():
                rec = hits.setdefault(
                    name, {"matches": 0, "to_2022": 0, "by_column": [0, 0, 0], "within_one": 0}
                )
                # Compare rounded integers only. Keep both nearest values if exactly half.
                if abs(value - x) <= F(1, 2):
                    rec["matches"] += 1
                    if name == "cif_plus_duty_thousand_usd":
                        annual[str(y)] += 1
                    rec["to_2022"] += y <= 2022
                    rec["by_column"][i] += 1
                rec["within_one"] += abs(value - x) <= F(3, 2)
            total += 1
    return {"cells": total, "cif_duty_exact_by_year": dict(annual), "candidates": hits}


def older(folder):
    """Original monthly final releases, two tin mill groups. Keep separate vintages."""
    partners = dict(zip(COUNTRIES[1:], ORIGINS, strict=True))
    values = Counter()
    for t in MONTHS:
        year = month(t).year
        if not 2020 <= year <= 2025:
            continue
        with ZipFile(folder / zipname(t)) as z:
            for line in z.read("fstldata.txt").decode("latin1").splitlines():
                c, (kind, g), _, kg, _ = parse_line(line, t)
                if c in partners and kind + g in ("C29", "C29A"):
                    check(line[5:35].strip() == partners[c], "Check final country name")
                    values[year] += kg
    check(len(values) == 6 and min(values.values()) > 0, "Monthly final scope")
    return values


def compare(printed, panel, archive, surveys):
    def annual(y, i, scope):
        return sum(panel[y, q, i, scope, CONS] for q in range(1, 5))

    years = range(2020, 2026)
    report = {str(y): sum(printed[y, q][0] for q in range(1, 5)) for y in years}
    by_scope = {
        s: {str(y): annual(y, 0, s) for y in years} for s in ("eight", "linked", "standard")
    }
    by_scope["original_monthly_finals"] = {str(y): archive[y] for y in years}
    change = {}
    for label, table_values in (("printed_as_is", report), *by_scope.items()):
        change[label] = [
            float(round(F(100 * table_values[y], table_values["2021"]) - 100, 3))
            for y in ("2024", "2025")
        ]
    check([round(x, 1) for x in change["printed_as_is"]] == [20.1, 127.1], "Published growth")
    comparison = {}
    for y in range(2023, 2026):
        raw = [annual(y, i, "linked") / KG_PER_ST for i in range(4)]
        ratios = [100 * surveys[g]["inbound"][y - 2023] / raw[i] for i, g in enumerate(GROUPS)]
        if y == 2025:
            check([float(round(r, 1)) for r in ratios] == [96.3, 93.9, 94.4], "Coverage estimates")
        comparison[str(y)] = {
            "inbound_pct_of_linked": [float(round(r, 3)) for r in ratios],
            "linked_world_short_tons": round(raw[2]),
            "linked_china_short_tons": round(raw[3]),
            "printed_all_sum": sum(printed[y, q][2] for q in range(1, 5)),
        }
    return {
        "printed_subject_sums": report,
        "subject_kg": by_scope,
        "subject_pct_change_2024_2025_vs_2021": change,
        "survey_comparison": comparison,
    }


def appendix(folder, previous, doc, surveys):
    require(
        (folder / "defs.html").read_text(),
        "CIF (Cost, Insurance, Freight) Import Value",
        "Estimates of calculated duty do not necessarily reflect amounts of duty paid",
    )
    quantities, currency, n = read(folder)
    q = grouped(quantities)
    e = table(doc)
    return {
        "monthly_fields": [len(quantities), len(currency)],
        "annual_fields_including_2026_ytd": n,
        "integer_comparisons": audit(e, q, grouped(currency)),
        **compare(e, q, older(previous), surveys),
    }
