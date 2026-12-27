"""Read dated BEA cross-border tables, separate affiliate accounts and both versions of SAFE."""

import csv
import hashlib
import io
import re
from collections import Counter
from decimal import Decimal
from zipfile import ZipFile

from openpyxl import load_workbook
from payment_calls import HERE
from pypdf import PdfReader

from data.evidence import anchors, archived, read

LEDGER = HERE / "payment-evidence.json"
EXPORTS = {
    1: "Exports of services",
    39: "Charges for the use of intellectual property n.i.e.",
    43: "Licenses for the use of outcomes of research and development",
    44: "Licenses to reproduce and/or distribute computer software",
    53: "Telecommunications, computer, and information services",
    55: "Computer services",
    56: "Computer software, including end-user licenses and customization",
    57: "Cloud computing and data storage services",
    58: "Other computer services",
}
LINES = [i + offset for offset in (0, 103) for i in EXPORTS]
REVIEW = ("All countries", "China", "Affiliated", "Unaffiliated")
PLACES = (
    *REVIEW,
    "Hong Kong",
    "Taiwan",
    "Japan",
    "India",
    "Ireland",
    "United Kingdom",
    "Germany",
    "Singapore",
    "U.S. parents' trade with their foreign affiliates",
    "U.S. affiliates' trade with their foreign parent groups",
)
YEARS = list(range(2015, 2026))
OTHER = {
    36: "Europe",
    52: "South and Central America",
    57: "Other Western Hemisphere",
    62: "Africa",
    69: "Middle East",
    86: "Asia and Pacific",
}


def check_inputs(root):
    docs = read(LEDGER)["documents"]
    raw = root / "software-rents/work"
    passages = 0
    for f, rec in docs.items():
        if "checks" in rec:
            p = archived(raw, (raw / f).stem, rec)
            if p != raw / f:
                raise ValueError("Check actual filename")
            anchors(p, rec, compact=True)
            passages += len(rec["checks"])
        else:
            with (raw / f).open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != rec["sha256"]:
                    raise ValueError(f"Bad digest for {f}")
    if (len(docs), passages) != (36, 60):
        raise ValueError("Expected 36 files and 60 passages")
    print(f"Verified {len(docs)} files and {passages} passages.")
    return raw


def title(s):
    return re.sub(r"\s*/\d+/$", "", " ".join(s.split())).strip()


def rows(raw, name):
    a = list(csv.reader(io.StringIO(raw.decode("cp1252"), newline="")))
    stamp = "October 6" if name[0] in "45" else "July 7"
    if (
        not a[0][0].startswith(f"Table {name}. ")
        or a[1][0].strip() != "[Millions of dollars]"
        or (a[3] != [f"Release Date: {stamp}, 2026"])
    ):
        raise ValueError(f"Unexpected vintage or units for table {name}")
    start = next(i for i, row in enumerate(a) if row and row[0] == "1")
    data = {}
    for row in a[start:]:
        if not row or not row[0].isdigit():
            continue
        k = int(row[0])
        if k in data or len(row) != len(a[start - 1]):
            raise ValueError("Unexpected row length or duplicate")
        data[k] = row
    return a[4:start], data


def geography(s):
    label = s.removeprefix("All countries, ")
    return label.capitalize() if label in ("affiliated", "unaffiliated") else label


def amount(s):
    if s in ("(*)", "(D)", "n.a.", "....."):
        return s
    if re.fullmatch(r"-?[0-9]+", s):
        return int(s)
    raise ValueError(f"Unknown BEA cell {s!r}")


def series(root):
    dataset = {}
    with ZipFile(root / "all23.zip") as file:
        if len(set(file.namelist())) != len(file.namelist()):
            raise ValueError("Duplicate member")
        for member in file.namelist():
            b = file.read(member)
            h, d = rows(b, "2.3")
            if (
                len(h) != 2
                or set(h[0][2:]) != {h[0][-1]}
                or h[1][2:] != list(map(str, range(1999, 2026)))
            ):
                raise ValueError(f"Unexpected area or years in {member}")
            name = geography(h[0][-1])
            if name in dataset or len(d) != 219:
                raise ValueError("Duplicate or incomplete table")
            for k in LINES:
                expected = EXPORTS[k if k < 104 else k - 103]
                if k == 104:
                    expected = "Imports of services"
                if title(d[k][1]) != expected:
                    raise ValueError(f"Check BEA line {k}")
            check = {
                "All countries": "world",
                "China": "china",
                "India": "india",
                "Japan": "japan",
                "Hong Kong": "hongkong",
                "Taiwan": "taiwan",
            }.get(name)
            if check and (root / (check + ".csv")).read_bytes() != b:
                raise ValueError(f"Standalone file differs for {name}")
            dataset[name] = d
    if len(dataset) != 94:
        raise ValueError("Expected 94 area, subtotal and affiliation files")
    return dataset


def reconcile(root, dataset):
    """A second presentation of the same observations. Keep the two axes unambiguous."""
    y, w = rows((root / "t21.csv").read_bytes(), "2.1")
    if y[-1][-11:] != list(map(str, YEARS)):
        raise ValueError("World years")
    for k in LINES:
        if w[k][-11:] != dataset["All countries"][k][-11:]:
            raise ValueError(f"World mismatch {k}")
    done = 0
    for table, positions, periods in (
        ("total", {1: 0}, 1),
        ("lic", {39: 0, 43: 4, 44: 5}, 14),
        ("tele", {53: 0, 55: 2, 56: 3, 57: 4, 58: 5}, 9),
    ):
        headers, data = rows((root / (table + ".csv")).read_bytes(), "2.2")
        names = set()
        for j, row in data.items():
            area = title(row[1])
            if area == "Other":
                area = OTHER[j] + ", other"
            if area in names:
                raise ValueError(f"Duplicate area {area}")
            names.add(area)
            for k, block in positions.items():
                for n, flow in enumerate(("Exports", "Imports")):
                    end = 29 + 27 * (block + n * periods)
                    if headers[0][end - 1] != flow or headers[-1][end - 11 : end] != list(
                        map(str, YEARS)
                    ):
                        raise ValueError("Transposed years or flows")
                    if k not in (1, 39, 53, 55) and title(headers[-2][end - 1]) != EXPORTS[k]:
                        raise ValueError(f"Transposed header {k}")
                    if dataset[area][k + 103 * n][-11:] != row[end - 11 : end]:
                        raise ValueError(f"Transposed values {area}, {k}, {flow}")
                    done += 11
        if names != set(dataset):
            raise ValueError("Transposed geography")
    if done != 94 * 18 * 11:
        raise ValueError("Transposed support")
    return {"areas": len(dataset), "standalone": 6, "world": len(LINES) * 11, "transposed": done}


def trade(root):
    tables = series(root)
    audit = reconcile(root, tables)
    for y in YEARS:
        for k in LINES:
            j = y - 2026
            for z in tables.values():
                amount(z[k][j])
    # Fixed current cross section and four reporting series only. Counts include subtotals.
    audit["symbols"] = dict(
        Counter(
            t[k][j]
            for t in tables.values()
            for k in LINES
            for j in range(-11, 0)
            if type(amount(t[k][j])) is str
        )
    )
    return {
        "audit": audit,
        "lines": LINES,
        "amounts": {
            a: {
                str(y): [amount(tables[a][k][y - 2026]) for k in LINES]
                for y in (YEARS if a in REVIEW else [2025])
            }
            for a in PLACES
        },
    }


def affiliates(root):
    t = {
        k: rows((root / f"s{k}.csv").read_bytes(), k)
        for k in ("4.1", "4.2", "4.3", "4.4", "5.1", "5.4")
    }

    def value(k, name, column, group=None):
        headers, data = t[k]
        (row,) = [z for z in data.values() if title(z[1]) == name]
        (col,) = [
            i
            for i, y in enumerate(headers[-1])
            if y == "2024"
            and title(headers[-2][i]) == column
            and (group is None or title(headers[0][i]) == group)
        ]
        return amount(row[col])

    hosts = ("All countries", "Ireland", "China")
    per = {}
    for h in hosts:
        by_target = [
            value("4.2", h, "Total", d)
            for d in (
                "To all foreign countries",
                "To the host country",
                "To other foreign countries",
            )
        ]
        third = value("4.2", h, "To unaffiliated persons", "To other foreign countries")
        info = value("4.1", "Information", h)
        if (
            by_target[0] != value("4.1", "All industries", h)
            or by_target[0] != value("4.4", h, "All industries")
            or info != value("4.4", h, "Information")
        ):
            raise ValueError(f"Outbound sector check {h}")
        inbound = [
            value("5.1", i, h)
            for i in (
                "All industries",
                "Information",
                "Software publishers",
                "Computer systems design and related services",
            )
        ]
        if inbound[:2] != [value("5.4", h, i) for i in ("All industries", "Information")]:
            raise ValueError(f"Inbound sector check {h}")
        per[h] = {
            "total_host_elsewhere": by_target,
            "elsewhere_unaffiliated": third,
            "information": info,
            "publishers": value("4.1", "Software publishers", h),
            "systems": value("4.1", "Computer systems design and related services", h),
            "inbound_total_info_publishers_systems": inbound,
        }
    categories = {}
    for item in (
        "All industries",
        "Information",
        "Software publishers",
        "Computer systems design and related services",
        "Computing infrastructure providers, data processing, web hosting, and related services",
    ):
        values = [
            value("4.3", item, "Total", d)
            for d in (
                "To all foreign countries",
                "To the host country",
                "To other foreign countries",
            )
        ]
        if value("4.1", item, "All countries") != values[0] or abs(values[0] - sum(values[1:])) > 1:
            raise ValueError(f"World sector check {item}")
        categories[item] = values + [
            value("4.3", item, "To unaffiliated persons", "To other foreign countries")
        ]

    def all_destinations(k, item):
        return [
            value(k, item, column, group)
            for group in (
                "To all foreign countries",
                "To the host country",
                "To other foreign countries",
            )
            for column in ("Total", "To other foreign affiliates", "To unaffiliated persons")
        ]

    controls = {
        s: all_destinations("4.3", s)
        for s in ("All industries", "Information", "Software publishers")
    }
    controls["Ireland"] = all_destinations("4.2", "Ireland")
    if controls["All industries"] != all_destinations("4.2", "All countries"):
        raise ValueError("Check affiliate margins for the world")
    return {
        "by_location": per,
        "world_total_host_elsewhere_elsewhere_unaffiliated": categories,
        "comparison_margins": controls,
    }


def bop(root):
    """Return annual credits, absolute debits and net flows rounded to USD millions."""

    def extract(fn):
        w = load_workbook(root / fn, read_only=True, data_only=True)

        def period(sheet):
            a = list(w[sheet].iter_rows(max_row=53, values_only=True))
            if not any("100 million" in str(x) or "亿美元" in str(x) for row in a[:4] for x in row):
                raise ValueError("BOP units")
            if "1.A.b.9" not in str(a[41][0]) or "1.A.b.8" not in str(a[38][0]):
                raise ValueError("BOP positions")
            return a

        try:
            key = "USD" if fn == "safe.xlsx" else "美元"
            annual, quarterly = [period(s) for s in w.sheetnames if key in s]
            if annual[3].count(2025) != 1 or "2026Q2" not in quarterly[3]:
                raise ValueError("SAFE vintage")
            j = annual[3].index(2025)
            cols = [quarterly[3].index(f"2025Q{q}") for q in range(1, 5)]
            values = {}
            for i in range(15, 54):
                x = Decimal(str(annual[i - 1][j])) * 100
                total = sum(Decimal(str(quarterly[i - 1][c])) * 100 for c in cols)
                if abs(x - total) > Decimal("0.01"):
                    raise ValueError(f"Quarterly totals at {i}")
                values[i] = x
            for i in range(15, 54, 3):
                if abs(values[i] - values[i + 1] - values[i + 2]) > Decimal("0.01"):
                    raise ValueError("Debit sign or total")
            return {
                k: [round(values[i + 1]), -round(values[i + 2]), round(values[i])]
                for k, i in zip(
                    (
                        "total",
                        "manufacturing",
                        "repair",
                        "transport",
                        "travel",
                        "construction",
                        "insurance",
                        "finance",
                        "ip",
                        "tci",
                        "business",
                        "personal",
                        "government",
                    ),
                    range(15, 54, 3),
                    strict=True,
                )
            }
        finally:
            w.close()

    x = extract("safe-cn.xlsx")
    if x != extract("safe.xlsx"):
        raise ValueError("SAFE translations")
    return x


def commerce(root):
    """All 12 mutually exclusive services and the published total. Preserve reported net."""
    s = title(PdfReader(root / "mft.pdf").pages[98].extract_text())
    labels = re.findall(
        r"([\u4e00-\u9fff、\s]+) ((?:[0-9,]+\.\d+ -?[0-9.]+ ){3}-?[0-9,.]+ -?[0-9,.]+)", s
    )
    classes = {
        "总计": "total",
        "运输": "transport",
        "旅行": "travel",
        "建筑": "construction",
        "保险服务": "insurance",
        "金融服务": "finance",
        "电信、计算机和信息服务": "tci",
        "知识产权使用费": "ip",
        "个人、文化和娱乐服务": "personal",
        "维护和维修服务": "repair",
        "加工服务": "manufacturing",
        "其他商业服务": "business",
        "政府服务": "government",
    }
    out = {}
    for key, values in labels:
        name = classes[key.replace(" ", "").split("上年同期")[-1]]
        data = [Decimal(t.replace(",", "")) for t in values.split()]
        row = [int(data[i] * 100) for i in (2, 4, 6)]
        if any(v * 10 != int(v * 10) for v in data) or abs(row[0] - row[1] - row[2]) > 10:
            raise ValueError("Check reported signs and rounding")
        out[name] = row
    if set(out) != set(classes.values()) or len(labels) != 13:
        raise ValueError(f"Missing commerce rows {list(out)}")
    if out["tci"][:2] != [113120, 41410] or out["ip"][2] != -33670:
        raise ValueError("Cross-check Chinese table units against the annual digital trade release")
    return out


def national():
    """Small reviewed extracts from the US investment and Chinese industry tables."""
    docs = read(LEDGER)["documents"]

    def row(name):
        return [p["text"] for p in docs[name]["checks"]]

    def pair(name):
        rows = row(name)[1:]
        return {
            k: [int(1000 * Decimal(x)) for x in s.split()[-2:]]
            for k, s in zip(("total", "prepackaged", "custom", "own"), rows, strict=True)
        }

    industry = [Decimal(re.search(r"[\d.]+", x)[0]) for x in row("fujian.html")]
    if industry[0] != sum(industry[2:]):
        raise ValueError("MIIT industry partition")
    us = pair("nipa56.html")
    if any(us["total"][i] != sum(v[i] for k, v in us.items() if k != "total") for i in range(2)):
        raise ValueError("Nominal investment categories")
    return {
        "us_investment_musd_25_24": us,
        "us_2017_price_index_milli_25_24": pair("nipa54.html"),
        "cn_industry_100m_rmb": [int(x) for x in (industry[0], *industry[2:])],
        "cn_industry_exports_musd": int(industry[1] * 100),
    }


def raw_inputs(root):
    folder = check_inputs(root)
    return {
        "trade": trade(folder),
        "affiliates": affiliates(folder),
        "bop": bop(folder),
        "commerce": commerce(folder),
    }
