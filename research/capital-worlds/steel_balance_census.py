"""Offline reader for Census USA Trade Online quantity reports. No values or unit values."""

import calendar
import json
import re
from collections import Counter
from hashlib import sha256

from steel_balance_sources import HERE, pages, require
from steel_balance_trade import FREE, PLATE
from trade_forecast_data import check

URL = "https://usatradeonline.census.gov/api/reports/build-totals-report"
YEARS = range(2014, 2027)
DATES = [100 * y + m for y in YEARS for m in range(1, 13) if 100 * y + m <= 202610]
BLOCKS = {"annual": YEARS, "2014": DATES[:60], "2019": DATES[60:108], "2023": DATES[108:]}
SPOTS = {"annual": [2014, 2015, 2018, 2024], "monthly": [201408, 202309, 202402]}
PLATES = ("7210110000", "7210120000", "7212100000")
PLATE_CODE = PLATES[1]
TIN_X = (*PLATES, "7210500000")
TIN_M = (*TIN_X, "7210500020", "7210500090")
CAN_X = ("7310210000",)
CAN_M = ("7310210025", "7310210050", "7310210070", "7310210075")
TOTAL, DOMESTIC, FOREIGN = "Total Exports", "Domestic Exports", "Foreign Exports"
WORLD, CN, KR, JP = "World Total", "China", "Korea, South", "Japan"
GEN, CONS = "Quantity 1 (Gen)", "Quantity 1 (Cons)"
ORIGINS = {"1": WORLD, "5700": CN, "5800": KR, "5880": JP, "1220": "Canada", "2010": "Mexico"}


def date_label(t):
    if t < 10000:
        return "2026 through October" if t == 2026 else str(t)
    return f"{calendar.month_name[t % 100]} {t // 100}"


def canon(req):
    return json.dumps(req, sort_keys=True, separators=(",", ":")).encode()


def requests(folder, cans=False):
    """Exact public report selections, including the separate annual control."""
    codes = ("1", "5700", "1220", "2010") if cans else ("1", "5700", "5800", "5880")
    partners = {k: ORIGINS[k] for k in codes}
    if not cans:
        body = json.loads((folder / "uto_partners.json").read_bytes())
        for x in body["data"]:
            if x["level1_code"] == "1":
                k, label = x["level2_code"], x["level2_label"]
                check(x["level1_label"] == WORLD and partners.get(k, label) == label, "Partner id")
                partners[k] = label
        check(len(partners) == 250, "Individual countries")

    def report(flow, dates, all_countries=False):
        exporting = flow == "e"
        codes = (CAN_X if exporting else CAN_M) if cans else (TIN_X if exporting else TIN_M)
        result = {
            "dataset": "hs_dist_" + flow,
            "page": 1,
            "itemsPerPage": 25,
            "paginateBy": "commodities",
            "commodities": list(codes),
            "district": ["all"],
            "time": list(map(str, dates)),
            "countries": ["1"] if exporting else list(partners)[: None if all_countries else 4],
        }
        if exporting:
            result.update(measures=["Quantity 1"], domesticforeign=["all", "1", "2"])
        else:
            result.update(measures=[GEN, CONS], countrySubcode=["all"], rateProvision=["all"])
        return result

    prefix = "utocan" if cans else "uto"
    reports = {f"{prefix}_{f}_{n}.json": report(f, b) for f in "ei" for n, b in BLOCKS.items()}
    if not cans:
        reports.update({f"uto_partners_{n}.json": report("i", b, True) for n, b in SPOTS.items()})
    return reports, partners


def cell_code(label, choices, t, exporting):
    code = label.split(" ", 1)[0]
    unit = "(no)" if code.startswith("7310") else "(kg)"
    check(code in choices and label.endswith(unit), "Commodity scope or unit")
    if t > 10000 and not exporting:
        if code.startswith("721050"):
            check((code == TIN_X[-1]) == (t <= 202106), "Chromium code change")
        if code in CAN_M[1:]:
            check((code == CAN_M[1]) == (t <= 202506), "Aerosol code change")
    return code


def report_cells(doc, req, names, *, districts=None, sparse=False):
    """Check the complete result, dimension labels, units and uniqueness before pooling."""
    data = doc["data"]
    exporting = req["dataset"] == "hs_dist_e"
    dates = {date_label(int(t)): int(t) for t in req["time"]}
    codes = set(req["commodities"])
    # Two codes in this dictionary are labeled Yemen. Neither occurs here.
    allowed = Counter(names[k] for k in req["countries"])
    check(
        data
        and doc["message"] is None
        and doc["totalPages"] == 1
        and doc["totalVerticalPages"] == 0
        and doc["totalNodes"] == len(data)
        and doc["totalRows"] == len(codes),
        "Incomplete Census report",
    )
    if districts is None:
        where = {"All Districts": "all"}
    else:
        where = {v: k for k, v in districts.items()}
        check(len(where) == len(districts) and list(districts) == req["district"], "District scope")
    out = {}
    for row in data:
        t = dates.get(row["time_id"])
        origin = row["countries_label"]
        check(
            t is not None and allowed[origin] == 1 and row["district_label"] in where,
            "Country, time or district",
        )
        code = cell_code(row["commodities_label"], codes, t, exporting)
        if exporting:
            channel = row["df_label"]
            check(channel in (TOTAL, DOMESTIC, FOREIGN), "Export status")
            parts = [(channel, row["Quantity 1"])]
        else:
            check(
                row["cty_subco_label"] == "All Country Subcodes"
                and row["rate_prov_label"] == "All Rate Provisions",
                "Import filter",
            )
            check(req["measures"] in ([GEN, CONS], [CONS]), "Import units")
            parts = [(m, row[m]) for m in req["measures"]]
        for kind, value in parts:
            key = t, code, origin, kind
            if districts is not None:
                key += (where[row["district_label"]],)
            check(key not in out and re.fullmatch("[0-9]+", value), "Duplicate or missing quantity")
            out[key] = int(value)
    check(sparse or {k[0] for k in out} == set(dates.values()), "Missing date")
    return out


def reconcile(values, annual, dates, export_codes):
    """Every reported annual cell has to equal its monthly sum, including explicit zeros."""
    totals = Counter()
    for (t, c, g, k), v in values.items():
        totals[t // 100, c, g, k] += v
    check(dict(totals) == annual and set(dates) == {x[0] for x in values}, "Annual versus monthly")
    for t in dates:
        for c in export_codes:
            s = t, c, WORLD
            check(
                (*s, TOTAL) in values
                and values[*s, TOTAL]
                == values.get((*s, DOMESTIC), 0) + values.get((*s, FOREIGN), 0),
                "Missing total or nonadditive domestic and foreign exports",
            )


def exhaustive(rows, reference):
    """World less the 249-country selection, by period, code and measure."""
    gap = Counter()
    for (t, c, g, k), v in rows.items():
        if g in (WORLD, CN, KR, JP):
            check(reference.get((t, c, g, k)) == v, "Different selections changed mass")
        gap[t, c, k] += v if g == WORLD else -v
    times = {x[0] for x in rows}
    expected = {k: v for k, v in reference.items() if k[0] in times and k[3] in (GEN, CONS)}
    check(
        gap and all(rows.get(k) == v for k, v in expected.items()) and not any(gap.values()),
        "Individual countries do not add to world",
    )
    return len(gap)


def rollup(values, cans=False):
    """Keep codes on the can side. Combine only the two identified coatings on steel."""
    out = Counter()
    for (t, c, g, k), v in values.items():
        group = c if cans else PLATE if c in PLATES else FREE
        out[t, group, g, k] += v
    return out


def read_report(folder, name, request, names, *, districts=None, sparse=False):
    ledger = json.loads((HERE / "steel_balance_inputs.json").read_bytes())
    check(
        ledger["post_sha256"][name] == sha256(canon(request)).hexdigest()
        and ledger["documents"][name][0] == URL,
        "Reproduce report selection",
    )
    return report_cells(
        json.loads((folder / name).read_bytes()), request, names, districts=districts, sparse=sparse
    )


def panel(folder, cans=False):
    reports, names = requests(folder, cans)
    series = {}
    totals = {}
    checks = {}
    for n, q in reports.items():
        rows = read_report(folder, n, q, names)
        if n.startswith("uto_partners_"):
            checks[n] = exhaustive(rows, totals if n.endswith("annual.json") else series)
            continue
        target = totals if n.endswith("annual.json") else series
        check(target.keys().isdisjoint(rows), "Duplicate report period")
        target.update(rows)
    reconcile(series, totals, DATES, CAN_X if cans else TIN_X)
    pooled = rollup(series, cans)
    for t in DATES:
        for group in (
            ((CAN_M[0], CAN_M[1]) if t <= 202506 else (CAN_M[0], *CAN_M[2:]))
            if cans
            else (PLATE, FREE)
        ):
            for f in (GEN, CONS):
                base = t, group, WORLD, f
                origins = (CN, "Canada", "Mexico") if cans else (CN, KR, JP)
                check(
                    base in pooled and pooled[base] >= sum(pooled[t, group, a, f] for a in origins),
                    "Import coverage",
                )
    return pooled, {
        "monthly_quantities": len(series),
        "annual_quantities_including_2026_ytd": len(totals),
        "fully_checked_world_cells": sum(checks.values()),
        "months": len(DATES),
        "reports": len(reports),
    }


def documentation(folder):
    require(
        pages(folder / "utoguide.pdf")(1),
        "no log in, nor do you need to create an account to make a report",
    )
    require(
        (folder / "utorevisions.html").read_text(),
        "Each June not seasonally adjusted goods data is revised",
        "data for the prior three years are recompiled",
        "and USA Trade Online.",
    )
    page = pages(folder / "utoc72.pdf")(10)
    require(
        page,
        "7210.11.0000",
        "7210.12.0000",
        "7210.50.0000",
        "7212.10.0000",
        "Plated or coated with tin kg",
        "chromium oxides kg",
    )
    for y, page_no in [(2016, 7), (2017, 7), (2024, 6)]:
        require(
            pages(folder / f"utoS{y}.pdf")(page_no),
            "7310.21.0000",
            "Cans which are to be closed by soldering or crimping No.",
        )
    require(
        pages(folder / "uto484.pdf")(11),
        "7310.21.0050 Discontinued",
        "7310.21.0070 and 7310.21.0075) 2025/07/01",
        "of a kind used for aerosols",
    )
    require(
        pages(folder / "utoHTSnotes.pdf")(1),
        "packing containers entered with the goods therein shall be classified with the goods",
    )
