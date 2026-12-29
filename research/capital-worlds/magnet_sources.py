"""Read the 31 public documents offline. No inference from a country to a customer."""

import json
import logging
import re
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader
from steel_balance_buffer import reserves
from steel_balance_census import CN, CONS, GEN, URL, WORLD, date_label
from trade_forecast_data import check

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
CODE = "8505110070"
CODES = {
    f"85051100{i}0": s
    for i, s in zip(
        (1, 3, 5, 7, 9),
        (
            "Alnico",
            "Ceramic",
            "Sintered Samarium-cobalt",
            "Sintered Neodymium-iron-boron",
            "of metal",
        ),
        strict=True,
    )
}
DATES = [100 * y + m for y in range(2023, 2027) for m in range(1, 13) if 100 * y + m <= 202610]
KG = "Quantity 2 (Gen)"
USE = "Quantity 2 (Cons)"
MEASURES = [GEN, KG, CONS, USE]


def requests(origins):
    """Reproduce the four USA Trade Online POST bodies in their original order."""
    countries = {"1": WORLD}
    for row in origins["data"]:
        if row["level1_code"] == "1":
            key = row["level2_code"]
            check(key not in countries and row["level1_label"] == WORLD, "Country hierarchy")
            countries[key] = row["level2_label"]
    check(len(countries) == 250 and countries["5700"] == CN, "Countries changed")

    def query(times, codes=(CODE,), ids=("1", "5700")):
        return dict(
            dataset="hs_dist_i",
            page=1,
            itemsPerPage=25,
            paginateBy="commodities",
            commodities=list(codes),
            district=["all"],
            time=list(map(str, times)),
            countries=list(ids),
            measures=MEASURES,
            countrySubcode=["all"],
            rateProvision=["all"],
        )

    return countries, {
        "annual": query(range(2023, 2027)),
        "monthly": query(DATES),
        "broad": query(DATES, CODES),
        "partners": query(DATES[12:36], ids=countries),
    }


def parse(raw, query, names):
    data = raw["data"]
    times = {date_label(int(t)): int(t) for t in query["time"]}
    codes = query["commodities"]
    selected = [names[k] for k in query["countries"]]
    check(
        data
        and raw["totalPages"] == 1
        and raw["totalRows"] == len(codes)
        and raw["totalNodes"] == len(data)
        and raw["totalVerticalPages"] == 0
        and raw["message"] is None,
        "Incomplete report",
    )
    out = {}
    for row in data:
        country = row["countries_label"]
        label = row["commodities_label"]
        code = label.split()[0]
        check(
            row["district_label"] == "All Districts"
            and row["cty_subco_label"] == "All Country Subcodes"
            and row["rate_prov_label"] == "All Rate Provisions"
            and selected.count(country) == 1
            and code in codes
            and CODES[code].casefold() in label.casefold()
            and label.endswith("(no)"),
            "Wrong import scope",
        )
        for metric in MEASURES:
            key = times[row["time_id"]], country, code, metric
            value = row[metric]
            check(key not in out and re.fullmatch("[0-9]+", value), "Missing or duplicate quantity")
            out[key] = int(value)
    # Individual partners are sparse. Do not turn absent cells into observations.
    expected = {
        (t, c, k, m) for t in times.values() for c in (WORLD, CN) for k in codes for m in MEASURES
    }
    check(expected <= out.keys(), "Missing required country-month")
    return out


def reconcile(monthly, annual, broad, partners):
    for (y, c, k, m), total in annual.items():
        actual = sum(monthly[t, c, k, m] for t in DATES if t // 100 == y)
        check(total == actual, "Annual mismatch")
    check(all(broad[key] == value for key, value in monthly.items()), "Scope mismatch")
    for t in DATES[12:36]:
        for m in MEASURES:
            k = t, WORLD, CODE, m
            china = t, CN, CODE, m
            other = sum(
                v for (d, c, _, u), v in partners.items() if d == t and u == m and c != WORLD
            )
            check(other == partners[k] == monthly[k], f"Origins, {t}, {m}")
            check(partners[china] == monthly[china], "China selection")


def compare(series, year, first, last=12):
    """First monthly return since a shortfall and peak cumulative shortfall."""
    prior, now = ([series[y * 100 + m] for m in range(first, last + 1)] for y in [year - 1, year])
    peak = reserves(now, prior)[0]
    gap, trough, return_month, caught_up = 0, None, None, None
    for month, (a, b) in enumerate(zip(prior, now, strict=True), first):
        if gap > 0 and b >= a and return_month is None:
            return_month = month
        gap += a - b
        if gap == peak and peak and trough is None:
            trough = month
        if trough and gap <= 0 and caught_up is None:
            caught_up = month
    return [sum(prior), sum(now), peak, trough, gap, return_month, caught_up]


def summaries(monthly, annual, broad, partners):
    def series(c, m=KG):
        return {t: monthly[t, c, CODE, m] for t in DATES}

    def pair(s, start, end):
        return [sum(s[100 * y + i] for i in range(start, end + 1)) for y in (2024, 2025)]

    def rest(c):
        return {t: series(WORLD)[t] - series(c)[t] for t in DATES}

    prior = read(HERE.parent / "leverage" / "shipments.json")["articles"]["us_imports"]["china"]
    wide = {t: sum(broad[t, CN, code, GEN] for code in CODES) for t in DATES}
    windows = [("jan_through_cut", 1, 12), ("early", 6, 7), ("late", 9, 10)]
    germany = {t: partners[t, "Germany", CODE, KG] for t in DATES[12:36] if t % 100 in (4, 5, 6)}
    quantities = {"kg": series(CN), "articles": series(CN, GEN), "consumption_kg": series(CN, USE)}
    return {
        "imports": {
            k: [[s[y * 100 + m] for m in range(4, 10)] for y in [2024, 2025]]
            for k, s in quantities.items()
        },
        "checks": {
            "fields": [len(d) for d in (monthly, annual, broad, partners)],
            "china_2025": {
                k: {str(first): compare(s, 2025, first) for first in [1, 3, 4, 5]}
                for k, s in quantities.items()
            },
            "april_kg": {
                str(y): compare(series(CN), y, 4, 10 if y == 2026 else 12)
                for y in [2024, 2025, 2026]
            },
            "q2_kg": {
                "world": pair(series(WORLD), 4, 6),
                "others": pair(rest(CN), 4, 6),
                "germany": pair(germany, 4, 6),
            },
            "broad_census_comtrade": {
                label: [pair(wide, a, b), prior["2025"][label]] for label, a, b in windows
            },
        },
    }


def deliveries(paths):
    """Read quarter, YTD and comparators. Check the reprints independently."""
    result = {}
    for q in (2, 3):
        for y in (25, 26):
            text = PdfReader(paths[f"q{q}{y}.pdf"]).pages[0].extract_text()
            rows = [s.split() for s in text.splitlines() if s.split()[:1] == ["LYRIQ"]]
            check(len(rows) == 1 and len(rows[0]) == 7, "Unexpected LYRIQ row")
            for delta in (0, 1):
                year = 2000 + y - delta
                vals = tuple(int(rows[0][i + delta].replace(",", "")) for i in (1, 4))
                check(result.setdefault((year, q), vals) == vals, "GM changed comparison")
    for year in (2024, 2025, 2026):
        quarter, ytd = result[year, 3]
        check(ytd == result[year, 2][1] + quarter, "GM YTD mismatch")
    return {str(y): [result[y, 2][0], result[y, 3][0]] for y in (2024, 2025, 2026)}


def configurations(files):
    """Read only the PM motor counts and ratings on these two specified applications."""
    rows = []
    for name, page in [("epaRWD.pdf", 18), ("awd.pdf", 14)]:
        pdf = PdfReader(files[name])
        cover = pdf.pages[0].extract_text()
        (group,) = set(re.findall(r"SGMXT00[.]\d{4}", cover))
        text = " ".join(pdf.pages[page - 1].extract_text().split())
        (count,) = re.findall(
            r"(One|Two) (?:3-Phase )?AC Permanent Magnet [Ee]lectric motors?\b", text
        )
        if count == "One":
            (kw,) = re.findall(r"\(1 Rear\) (\d+) kW peak Power", text)
            motors = [("Rear", kw)]
        else:
            motors = re.findall(r"(Front|Rear) Drive Motor: (\d+) kW\b", text)
            check([pos for pos, _ in motors] == ["Front", "Rear"], "Ambiguous second motor")
        for pos, kw in motors:
            rows.append(
                ["design:" + group, "configured_with", f"motor:PM {pos.lower()} {kw} kW", name, 1]
            )
    return rows


def extract(root):
    """Byte locks plus page anchors, structured fields and cross-foot checks."""
    ledger = read(HERE / "magnet-files.json")["documents"]
    files = {}
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    for name, rec in ledger.items():
        path = archived(root, Path(name).stem, rec)
        if path.suffix != ".json":
            anchors(path, rec)
        files[name] = path
    check(len(files) == 31, "Wrong evidence vintage")
    edges = read(HERE / "magnet-graph.json")["edges"]
    check(
        configurations(files) == [e for e in edges if e[1] == "configured_with"],
        "Motor count, location or rating changed",
    )
    names, queries = requests(read(files["origins.json"]))
    tables = {}
    for name, body in queries.items():
        key = name + ".json"
        stamp = sha256(json.dumps(body).encode()).hexdigest()
        check(ledger[key]["url"] == URL and stamp == ledger[key]["post_sha256"], "Changed request")
        tables[name] = parse(read(files[key]), body, names)
    reconcile(**tables)
    return {"us_deliveries": deliveries(files), **summaries(**tables)}
