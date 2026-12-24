"""Keep projections, allocations, implementation and measured use distinct."""

import argparse
import re
from collections import Counter, defaultdict
from decimal import Decimal
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

from ct_sources import HERE, archived, documents, html_text, normalized, read, require
from pypdf import PdfReader

COUNTIES = ("bucks", "chester", "delaware", "montgomery", "philadelphia")
WORDS = {"four": 4, "six": 6, "eight": 8}
ROUND = "community charging round 1 – southeastern region"
PAGES = {"bucks": 2, "chester": 3, "delaware": 5, "montgomery": 7, "philadelphia": 8}


def company(s):
    """Join only within county. These two spelling variants were checked by location."""
    name = re.sub(r"[^\w]", "", normalized(s))
    return {
        "evgoservicesllcp": "evgoservicesllc",
        "itselectricpaincorporated": "itselectricpainc",
    }.get(name, name)


def entry(text):
    """Retain numbers even when a currency symbol is missing, never infer port counts from cost."""
    item = re.search(
        r"^(.+?)\s*:\s*(\$?)([\d,]+) (?:to )?for (\w+) (?:total )?"
        r"(dc fast|(?:on-street )?level 2) charging ports\b",
        text,
    )
    require(item, "unrecognized award description")
    name, symbol, value, number, connector = item.groups()
    count = WORDS[number] if number in WORDS else int(number)
    require(count > 0 and text.count("charging ports") == 1, "ambiguous quantity")
    return dict(
        recipient=company(name),
        ports=count,
        fast=count if connector == "dc fast" else 0,
        amount=int(value.replace(",", "")),
        symbol=bool(symbol),
    )


def announcement(path):
    raw = path.read_text()
    text = normalized(html_text(path))
    headline = int(re.search(r"will bring (\d+) new public ev charging ports", text)[1])
    start = raw.index("Below is a list of funding awards by county:</p>")
    tail = raw[start:]
    part = tail[: tail.index("Community Charging funding is being made")]
    parts = re.split(r"(Bucks|Chester|Delaware|Montgomery|Philadelphia) County", part)
    require(tuple(v.lower() for v in parts[1::2]) == COUNTIES, "county list")
    rows = []
    for county, fragment in zip(COUNTIES, parts[2::2], strict=True):
        items = re.findall(r"<li\b[^>]*>(.*?)</li>", fragment, flags=re.S)
        for li in items:
            data = normalized(unescape(re.sub("<[^>]+>", " ", li)))
            rows.append(dict(county=county, **entry(data)))
    require(len(rows) == part.lower().count("charging ports") == 35, "award rows")
    return headline, rows


def project_list(path):
    pages = PdfReader(path).pages
    rows = []
    county = group = None
    for page, source in enumerate(pages, 1):
        for line in normalized(source.extract_text().replace("\n", " | ")).split(" | "):
            line = line.strip()
            if line.endswith(" county") and not line.startswith("o "):
                county = line.removesuffix(" county")
                group = None
            elif line.startswith("•"):
                group = line[1:].strip()
            elif line.startswith("o "):
                require(group and county, "unlabelled project")
                if group == ROUND:
                    require(county in COUNTIES and PAGES[county] <= page <= 10, "round assignment")
                    rows.append(dict(county=county, **entry(line[2:])))
    require(len(pages) == 11 and len(rows) == 72, "project list")
    return rows


def group(rows, fields):
    cells = defaultdict(Counter)
    for r in rows:
        cell = cells[tuple(r[k] for k in fields)]
        cell["rows"] += 1
        for key in ("ports", "fast", "amount"):
            cell[key] += r[key]
    return cells


def summary(rows):
    return {k: sum(r[k] for r in rows) for k in ("ports", "fast")} | {"rows": len(rows)}


def reconcile(first, second):
    a, b = [group(data, ("county", "recipient")) for data in (first, second)]
    require(len(a) == len(first) and set(a) == set(b), "unmatched county or recipient")
    details = []
    for key in sorted(a):
        before, after = a[key], b[key]
        if before["ports"] != after["ports"] or before["amount"] != after["amount"]:
            details.append(
                dict(
                    county=key[0],
                    recipient=key[1],
                    before=before["ports"],
                    after=after["ports"],
                    same_amount=before["amount"] == after["amount"],
                    december_rows=after["rows"],
                )
            )

    def county_summary(data):
        return {c: summary([r for r in data if r["county"] == c]) for c in COUNTIES}

    return dict(
        matched=len(a),
        differences=details,
        october=summary(first),
        december=summary(second),
        october_by_county=county_summary(first),
        december_by_county=county_summary(second),
        missing_dollar_sign=sum(not r["symbol"] for r in second),
        ports_if_sign_required=sum(r["ports"] for r in second if r["symbol"]),
    )


def activity(path):
    text = normalized(html_text(path))
    pairs = re.findall(
        r"(\d+/\d+/\d+) to 9/30/26 ev charging sessions "
        r"[^0-9]*2 emissions reduced ([\d,]+) ([\d,]+) kwh",
        text,
    )
    require(len(pairs) == 2, "statewide usage series")
    return {
        day: dict(sessions=int(n.replace(",", "")), kwh=int(k.replace(",", "")))
        for day, n, k in pairs
    }


def allocations(path):
    rows = []
    total = None
    pages = PdfReader(path).pages
    for page in pages:
        for line in page.extract_text().splitlines():
            line = line.strip()
            if not line or line.startswith(("电动汽车充换电设施", "单位", "序号")):
                continue
            if line.startswith("合计"):
                require(total is None, "duplicate total")
                total = Decimal(line.split()[1].replace(",", ""))
                continue
            m = re.fullmatch(r"(\d+) (.+) ([0-9,]+\.[0-9])", line)
            require(m and int(m[1]) == len(rows) + 1, "allocation sequence or scale")
            rows.append((m[2], Decimal(m[3].replace(",", ""))))
    require(len(pages) == 34 and total and len(rows) == 1574, "allocation file")
    raw = len({k for k, _ in rows})
    rows = [(" ".join(k.split()), v) for k, v in rows]
    counts = Counter(k for k, _ in rows)
    return dict(
        lines=len(rows),
        raw_strings=raw,
        printed_names=len(counts),
        once=sum(n == 1 for n in counts.values()),
        most_rows=max(counts.values()),
        zero_lines=sum(v == 0 for _, v in rows),
        distinct_pairs=len(set(rows)),
        total_wan=str(total),
        sum_wan=str(sum(v for _, v in rows)),
        collapsed_wan=str(sum(v for _, v in set(rows))),
    )


def output(tables, image):
    plan = normalized(html_text(tables["sh-order"]))
    goal = re.search(r"本地新能源汽车年产量超过(\d+)万辆", plan)
    observed = {}
    for year in ("21", "22", "23", "24"):
        t = normalized(html_text(tables[f"sh-{year}"]))
        m = re.search(r"新能源汽车产量(\d+\.\d+)万辆", t)
        observed["20" + year] = int(Decimal(m[1]) * 10000)
    chart = read(HERE / "policy-files.json")["table_image"]
    require(
        urlsplit(chart["url"]).path in tables[chart["parent"]].read_text(),
        "image missing from bulletin",
    )
    require(
        chart["locator"] == "表7, 新能源汽车" and image.read_bytes()[:2] == b"\xff\xd8",
        "table locator",
    )
    # A human read the row and units from the digest-locked government scan.
    observed["2025"] = int(Decimal(chart["reported_in_10000"]) * 10000)
    return dict(goal_exclusive=int(goal[1]) * 10000, series=observed)


def build(root):
    inputs = documents("policy", root)
    img = archived(root / "policy", "table-7", read(HERE / "policy-files.json")["table_image"])
    headline, earlier = announcement(inputs["awards"])
    later = project_list(inputs["projects"])
    return dict(
        ports=dict(headline=headline, **reconcile(earlier, later)),
        usage=activity(inputs["aggregate"]),
        production=output(inputs, img),
        grants=allocations(inputs["sh-allocation"]),
    )


def verify(s):
    files = documents("policy")
    chart = read(HERE / "policy-files.json")["table_image"]
    require(len(files) == 18 and chart["bytes"] == 45731 and len(chart["sha256"]) == 64, "sources")
    ports = s["ports"]
    for date, n, k in (("october", 35, 489), ("december", 72, 523)):
        panel = ports[f"{date}_by_county"]
        require(set(panel) == set(COUNTIES), "counties")
        require(ports[date]["rows"] == n and ports[date]["ports"] == k, "award lists")
        for key in ("rows", "ports", "fast"):
            require(sum(v[key] for v in panel.values()) == ports[date][key], "county rollup")
    diff = ports["differences"]
    require(ports["matched"] == 35 and len(diff) == 4, "unexplained match")
    require([r["after"] - r["before"] for r in diff] == [10, 16, 12, -4], "county changes")
    require(
        sum(r["after"] - r["before"] for r in diff if r["same_amount"]) + 489
        == ports["headline"]
        == 515,
        "amount bridge",
    )
    require(
        ports["missing_dollar_sign"] == 1 and ports["ports_if_sign_required"] == 515, "parsing risk"
    )
    recent, all_time = s["usage"]["7/1/26"], s["usage"]["12/21/23"]
    require((recent["sessions"], recent["kwh"]) == (49378, 1928079), "quarterly use")
    require((all_time["sessions"], all_time["kwh"]) == (195601, 7716233), "reported total")
    series, goal = s["production"]["series"], s["production"]["goal_exclusive"]
    require([year for year, v in series.items() if v > goal] == ["2023", "2024"], "crossings")
    require(
        goal == 1200000
        and goal - series["2025"] == 38900
        and series["2025"] == int(Decimal(chart["reported_in_10000"]) * 10000),
        "year-end gap",
    )
    require(
        round(100 * (series["2025"] / series["2024"] - 1), 1) == float(chart["growth_percent"]),
        "scan",
    )
    names = s["grants"]
    require(
        [names[k] for k in ("lines", "raw_strings", "printed_names", "distinct_pairs")]
        == [1574, 797, 618, 1472],
        "recipient counts",
    )
    error = Decimal(names["total_wan"]) - Decimal(names["sum_wan"])
    require(
        error == Decimal("0.2") and abs(error) < (1 + names["lines"]) * Decimal("0.05"),
        "rounding range",
    )
    print("35 county-recipient matches, five production years, 1574 allocation rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    s = read(HERE / "policy.json")
    verify(s)
    if args.check:
        require(build(args.check) == s, "policy evidence differs")
        print("Validated the table image digest and source link. The row transcription is manual.")


if __name__ == "__main__":
    main()
