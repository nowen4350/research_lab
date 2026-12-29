"""Independent soybean dispatch records on three clocks. Dates are inclusive."""

import csv
import json
from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple

from soy_annual import trade
from soy_inputs import manifest, verify
from soy_routes import BR, CN, require, tonnes, turnover

DAY = timedelta(days=1)
CHINA = "China"


class Load(NamedTuple):
    first: date
    last: date
    buyer: str
    kg: int


def brazil(folder):
    meta = json.loads((folder / "mdic-api.json").read_bytes())
    require(
        meta["success"] and meta["data"]["year"] == "2026" and meta["data"]["monthNumber"] == "11",
        "MDIC cutoff",
    )
    result = []
    for name, info in manifest("shipping").items():
        if not name.startswith("br-"):
            continue
        body = json.loads((folder / name).read_bytes())
        rows = body["data"]["list"]
        query = info["query"]
        require(
            body["success"]
            and rows
            and query["flow"] == "export"
            and query["monthDetail"]
            and query["filters"] == [{"filter": "subHeading", "values": ["120190"]}],
            "MDIC query",
        )
        seen = set()
        for r in rows:
            y, m = int(r["year"]), int(r["monthNumber"])
            start, end = date(y, m, 1), date(y, m, monthrange(y, m)[1])
            buyer, kg = r["country"], int(r["metricKG"])
            require(
                r["subHeadingCode"] == "120190"
                and buyer
                and kg >= 0
                and int(r["metricFOB"]) >= 0
                and query["period"]["from"] <= start.isoformat()[:7] <= query["period"]["to"]
                and (start, buyer) not in seen,
                "MDIC scope or duplicate",
            )
            seen.add((start, buyer))
            result.append(Load(start, end, buyer, kg))
    expected = {
        date(y, m, 1)
        for y in (2017, 2018, 2019, 2023, 2024, 2025, 2026)
        for m in range(1, 13)
        if (y, m) < (2026, 12)
    }
    require(
        {r.first for r in result if r.buyer == CHINA and r.kg > 0} == expected
        and len({(r.first, r.buyer) for r in result}) == len(result),
        "MDIC missing month",
    )
    return result


def reporting_week(end, marketing):
    """A Thursday report may contain two disjoint marketing-year segments."""
    a, b = map(int, marketing.split("/"))
    first = max(end - 6 * DAY, date(a, 9, 1))
    last = min(end, date(b, 8, 31))
    require(end.weekday() == 3 and b == a + 1 and first <= last, "Year or week")
    return first, last


def us_series(folder, weekly):
    group, source, dest = (
        ("exports", "wnn7-29tu", "CHINA, PEOPLES REPUBLIC OF")
        if weekly
        else ("inspection", "sruw-w49i", "CHINA")
    )
    info = json.loads((folder / f"{source}.json").read_bytes())
    descr = {c["fieldName"]: c.get("description", "") for c in info["columns"]}
    if weekly:
        require(
            "Friday through Thursday" in descr["wkexportscmy"]
            and "Shipments" in descr["wkexportscmy"],
            "Shipment definition",
        )
    else:
        require(
            "metric tons" in descr["mt"]
            and "service" in descr["cert_date"]
            and "rail or truck to Canada or Mexico" in (folder / "inspect.html").read_text(),
            "Inspection scope",
        )
    result = []
    count = 0
    for y in (2017, 2022):
        seen, spans = set(), set()
        with (folder / f"{group}-{y}.csv").open() as f:
            for row in csv.DictReader(f):
                end = date.fromisoformat(row["date" if weekly else "cert_date"][:10])
                buyer = row["country" if weekly else "destination"]
                kg = int(row["tonnes"]) * 1000
                n = int(row["observations"])
                start, stop = reporting_week(end, row["myear"]) if weekly else (end, end)
                if weekly:
                    require(
                        (row["unit"] == "Metric Tons" or (row["unit"] == "0" and not kg))
                        and n == 1,
                        "Weekly unit",
                    )
                key = (start, stop, buyer)
                require(
                    key not in seen
                    and kg >= 0
                    and n > 0
                    and buyer
                    and buyer != CHINA
                    and start <= stop,
                    "Shipment record",
                )
                seen.add(key)
                spans.add((start, stop))
                count += n
                result.append(Load(start, stop, CHINA if buyer == dest else buyer, kg))
        dates = sorted(spans)
        cutoff = date(2019, 12, 26) if y == 2017 else date(2026, 11, 30)
        require(
            0 < len(seen) < 50000 and dates[0][0] <= date(y, 1, 1) and dates[-1][1] >= cutoff,
            "US sample span",
        )
        for (_, last), (first, _) in zip(dates, dates[1:], strict=False):
            require(1 <= (first - last).days <= (1 if weekly else 3), "Reporting gap")
    require(any(r.buyer == CHINA and r.kg for r in result), "US origin")
    return result, count


def ledgers(folder):
    verify(folder, manifest("shipping"))
    f, n = us_series(folder, True)
    a, m = us_series(folder, False)
    b = brazil(folder)
    return {"MDIC": b, "AMS": a, "FAS": f}, {"MDIC": len(b), "AMS": m, "FAS": n}


def dates(y, m=1, n=12):
    end = y + int(n < m)
    return date(y, m, 1), date(end, n, monthrange(end, n)[1])


def first180(y):
    d = date(y, 3, 10) if y >= 2024 else date(y, 7, 6)
    return d, d + 179 * DAY


def bounds(rows, window):
    """All loads fully inside, then all with at least one possible date inside."""
    start, finish = window
    low, high = Counter(), Counter()
    for r in rows:
        if r.last >= start and r.first <= finish:
            high[r.buyer] += r.kg
            if start <= r.first and r.last <= finish:
                low[r.buyer] += r.kg
    require(start <= finish and sum(high.values()) > 0, "No coverage")
    return low, high


def totals(d):
    return d[CHINA], sum(d.values()) - d[CHINA], sum(d.values())


def changes(rows, w1, w2):
    lo1, hi1 = bounds(rows, w1)
    lo2, hi2 = bounds(rows, w2)
    if lo1 == hi1 and lo2 == hi2:
        t = turnover(lo1, lo2, target=CHINA)
        return [t["china"], t["elsewhere"], t["total"], *t["paired"]]
    return [
        [tonnes(a - d), tonnes(b - c)]
        for a, b, c, d in zip(totals(lo2), totals(hi2), totals(lo1), totals(hi1), strict=True)
    ]


def yearbook(folder, series):
    """ERS Table 38 reports marketing years through August 2025."""
    rows = defaultdict(dict)
    with (folder / "ers-oil.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["Table_number"] != "38":
                continue
            y = int(r["Marketing_Year"][:4])
            if y not in (2017, 2018, 2023, 2024):
                continue
            region = r["Geography_Desc"].strip()
            require(
                r["MY_Definition"] == "September–August"
                and r["Unit_Desc"] == "Thousand metric tons"
                and r["Timeperiod_Desc"] == "MY Total"
                and r["Commodity_Desc"] == "Soybeans"
                and r["Attribute_Desc"] == "U.S. Exports"
                and region not in rows[y],
                "ERS dimensions",
            )
            rows[y][region] = Decimal(r["Amount"]) * 10**6
    out = {}
    for y in (2017, 2018, 2023, 2024):
        m = rows[y]
        world = m.pop("World")
        require(abs(world - sum(m.values())) <= 100, "ERS table sum")
        entry = {"ERS": [tonnes(m[CHINA]), tonnes(world)]}
        for name in ("AMS", "FAS"):
            a, b = bounds(series[name], dates(y, 9, 8))
            require(a == b, "Partial marketing year")
            entry[name] = [tonnes(a[CHINA] - m[CHINA]), tonnes(sum(a.values()) - world)]
        out[str(y)] = entry
    return out


def compute(folder):
    data, raw = ledgers(folder)
    mdic = data["MDIC"]
    comparisons = {}
    for y in (2017, 2018, 2024, 2025):
        u = trade(folder, BR, y)[0]
        d, _ = bounds(mdic, dates(y))
        comparisons[str(y)] = [tonnes(d[CHINA] - u[CN]), tonnes(sum(d.values()) - sum(u.values()))]
    results = {}
    for y, m, n in (
        (2018, 1, 12),
        (2018, 7, 12),
        (2018, 9, 8),
        (2024, 1, 12),
        (2025, 1, 12),
        (2025, 2, 1),
        (2025, 2, 8),
        (2025, 3, 4),
        (2025, 4, 8),
        (2025, 9, 12),
        (2025, 9, 2),
        (2025, 10, 3),
        (2025, 9, 8),
        (2025, 10, 9),
        (2026, 1, 8),
    ):
        base, test = dates(y - 1, m, n), dates(y, m, n)
        results[f"{y}-{m:02}-{n:02}"] = {k: changes(s, base, test) for k, s in data.items()}
    for y in (2018, 2025):
        results[f"{y}-180"] = {k: changes(s, first180(y - 1), first180(y)) for k, s in data.items()}
    phases = {}
    for m, d, p, q in (
        (3, 10, 4, 12),
        (4, 13, 5, 13),
        (5, 14, 9, 5),
        (9, 6, 11, 9),
        (11, 10, 12, 31),
    ):
        periods = [(date(y, m, d), date(y, p, q)) for y in (2024, 2025)]
        phases[f"{m:02}{d:02}-{p:02}{q:02}"] = {
            k: changes(s, *periods) for k, s in data.items() if k != "MDIC"
        }

    def day_count(y):
        a, b = first180(y)
        return len({r.first for r in data["AMS"] if a <= r.first <= b})

    return {
        "unit": "tonnes vs year earlier. Start year, first and last month inclusive",
        "exact": ["China", "rest", "world", "paired minimum", "paired maximum"],
        "partial": "[min,max] for each of China, rest, world",
        "records": {k: len(s) for k, s in data.items()},
        "underlying": raw,
        "active_AMS_dates_180": {str(y): day_count(y) for y in (2017, 2018, 2024, 2025)},
        "MDIC_less_UN_China_world": comparisons,
        "Sep_Aug_ERS_levels_others_less_ERS_China_world": yearbook(folder, data),
        "periods": results,
        "US_2025_phases": phases,
    }
