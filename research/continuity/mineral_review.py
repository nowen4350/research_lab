"""Crosswalk the official list, named forms and distinct stockpile documents."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
from pypdf import PdfReader

from data.collections.build import materialize
from data.collections.catalog import GROUPS
from data.evidence import read

HERE = Path(__file__).resolve().parent
REPORT = "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf"
RISK = "https://pubs.usgs.gov/of/2025/1047/ofr20251047.pdf"
REG = "https://www.govinfo.gov/content/pkg/FR-2025-11-07/pdf/2025-19813.pdf"


def norm(s):
    return " ".join(s.split())


def government(root, keys):
    page = norm(PdfReader(root / "fr.pdf").pages[1].extract_text())
    final = page.split("minerals: aluminum, ", 1)[1].split(", and zirconium.")[0]
    names = ["Aluminum"] + [s.capitalize() for s in final.split(", ")] + ["Zirconium"]
    if len(names) != 60 or names != [x["name"] for x in keys["screens"][:60]]:
        raise ValueError("Federal list or coverage changed")
    research = PdfReader(root / "method.pdf")
    text = "\n".join(research.pages[i].extract_text() for i in (34, 35, 36))
    text = text.replace("concen-\ntrates", "concentrates")
    text = re.sub(r"\(high\s+purity\)\s+", "(high purity) ", text)
    pattern = (
        r"^(\d{1,2}) (.{2,64}?)\s+−?[0-9,]+ "
        r"(High|Elevated|Moderate|Limited|Negligible|Negative) "
    )
    rows = re.findall(pattern, text, re.MULTILINE)
    ranks = {int(i): {"form": name, "class": level} for i, name, level in rows}
    if sorted(ranks) != list(range(1, 85)) or len(rows) != 84:
        raise ValueError(f"Review table 4, missing {set(range(1, 85)) - ranks.keys()}")
    plan = PdfReader(root / "ampchanges.pdf")
    sheet = norm(" ".join(plan.pages[i].extract_text() for i in (2, 3))).lower()
    table = sheet.split("potenial acquisitions", 1)[1].split("potential conversions", 1)[0]
    if not all(k.lower() in table for k in keys["defense"]["proposal26"]):
        raise ValueError("Check proposed material names")
    return ranks


def statistics(root, keys):
    # Use exactly the same CSV decoder as the earlier 170-series screen.
    with ZipFile(root / "minerals.zip") as z, TemporaryDirectory() as tmp, duckdb.connect() as db:
        materialize(db, "minerals", z, GROUPS["minerals-v1"]["minerals"], tmp)
        count = db.execute("select count(*) from minerals").fetchone()[0]
        nrows = db.execute("""
            select chapter,commodity,detail,raw from minerals
            where statistics='Net import reliance' and period='2025'
        """).fetchall()
        imports = db.execute("""
            select chapter,commodity,detail,country,raw from minerals
            where section='Import Sources' and period='2021–24'
        """).fetchall()
    net = {}
    for r in nrows:
        net.setdefault(tuple(r[:3]), []).append(r[3])
    shares = {}
    for chapter, commodity, detail, partner, value in imports:
        cell = shares.setdefault((chapter, commodity, detail), {})
        if partner in cell:
            raise ValueError("Duplicate source")
        cell[partner] = value
    sizes = [count, len(nrows), len(imports), len(shares)]
    if sizes != [8886, 107, 720, 170]:
        raise ValueError(f"Check MCS extraction {sizes}")
    # Two natural mica lines have identical labels. Neither is in this crosswalk.
    by_name = {}
    for key, fields in keys["net"].items():
        (value,) = net[tuple(fields)]
        by_name[key] = value
    routes = {key: shares[tuple(fields)] for key, fields in keys["origin"].items()}
    return {"coverage": sizes, "net": by_name, "origins": routes}


def build(root):
    keys = read(HERE / "series.json")
    check_pages(root, keys)
    values = statistics(root, keys)
    ranks = government(root, keys)
    return {**values, "ranks": {str(k): v for k, v in ranks.items()}}


def leader(route):
    # Do not treat a residual group as a named source or assume it is diffuse.
    named = {k: v for k, v in route.items() if k != "Other countries"}

    def weight(raw):
        return int(raw.lstrip("><")) + (
            1 if raw.startswith(">") else -1 if raw.startswith("<") else 0
        )

    biggest = max(map(weight, named.values()))
    top = sorted(k for k, v in named.items() if weight(v) == biggest)
    value = named[top[0]]
    names = "/".join("Korea" if s == "Korea, Republic of" else s for s in top)
    mark = " †" if weight(route.get("Other countries", "0")) >= biggest else ""
    return f"{names} {value}%{mark}"


def net_label(row, values):
    if row["name"] == "Rubidium":
        return "100% (text)"
    v = values["net"].get(row["net"])
    if v in ("s", None, "NA"):
        return "—"
    if v == "E":
        return "exporter"
    if row["form"] in ("mixed lanthanides", "heavy group"):
        return f"group {v}%"
    return v + "%"


def report_row(row, values, covered):
    name = row["name"]
    p = row["page"]
    route = values["origins"].get(row["origin"])
    src = leader(route) if route else "—"
    rank = ", ".join(str(i) for i in row["risks"]) or "—"
    label = net_label(row, values)
    title = f"[{name}]({REPORT}#page={p})" if p else name
    if name in covered:
        title += " *"
    form = {"mixed lanthanides": "broad RE group", "heavy group": "heavy RE group"}.get(
        row["form"], row["form"]
    )
    return f"| {title} | {form} | {label} | {src} | {rank} |"


def ledger(values, keys):
    fy = keys["defense"]["fy25"]
    plan = keys["defense"]["proposal26"]
    covered = {name for item in fy.values() for name in item.split()}
    rows = keys["screens"]
    if (
        len(rows) != 62
        or len(fy) != 21
        or len(plan) != 19
        or len(covered) != 19
        or not covered <= {r["name"] for r in rows[:60]}
    ):
        raise ValueError("Check the coverage of the lists")
    if sum(net_label(r, values).startswith("100%") for r in rows[:60]) != 13:
        raise ValueError("Reconcile the 13 with the summary before updating")
    table = [report_row(row, values, covered) for row in rows]
    ranks = values["ranks"]
    group = values["origins"]
    if any(
        abs(sum(int(s) for s in partners.values()) - 100) > 2
        for partners in group.values()
        if all(v.isdecimal() for v in partners.values())
    ):
        raise ValueError("Unexpected reported percentages")
    details = []
    seen = set()
    for r in rows:
        for i in r["risks"]:
            if i in seen:
                raise ValueError("Duplicate risk rank")
            seen.add(i)
        if len(r["risks"]) > 1:
            forms = [f"{i} {ranks[str(i)]['form']}" for i in r["risks"]]
            details.append("- " + r["name"] + " includes " + ", ".join(forms) + ".")
    if len(seen) != 76:
        raise ValueError("Check risk crosswalk")
    heading = [
        "| Mineral | Form or comparison | US net reliance | Largest named source | Risk ranks |",
        "| --- | --- | ---: | --- | --- |",
    ]
    return "\n".join(
        [
            "# Sixty critical minerals and two additional precious metals",
            "",
            f"These are the [Interior list]({REG}#page=2) in order, followed separately by gold "
            "and osmium. [How to interpret the comparisons](minerals.md).",
            "",
            "A star marks our ingredient or material-name match to a fiscal 2025 "
            "[DLA acquisition ceiling](#defense-crosswalk). A dash means this comparison has no "
            "usable standalone value. The largest **named** source refers to imports in 2021–24. "
            "A dagger means the residual group could contain a partner at least as large. "
            "Source percentages can be rounded. Hong Kong is included with China where the "
            "chapter says so. Check the linked chapter for scope.",
            "",
            "Net reliance is the USGS 2025 estimate for the stated series. A named source can "
            "apply to a narrower form. Each group rate is shared and cannot be read as the rate "
            "for a single element. For example, the 67% covers rare-earth compounds and metals "
            "and the 100% covers the heavy subgroup. The reported 13 cases of full reliance "
            "use single listings, including the separate rubidium text. Do not add seven more. "
            "The two energy materials use [EIA evidence](minerals.md#energy).",
            "",
            f"[Table 4 of the USGS assessment]({RISK}#page=35) ranked 84 processes or forms "
            "by modeled economic losses. A smaller number means higher modeled risk. "
            "These ranks do not measure tonnage or military requirements.",
            "",
            *heading,
            *table[:60],
            "",
            "## Additional precious metals",
            "",
            *heading,
            *table[60:],
            "",
            "## Multiple processes",
            "",
            *details,
            "",
            "## Defense crosswalk",
            "",
            "The [published FY2025 plan](minerals.md#different-official-lists) and "
            "[proposed FY2026 changes](minerals.md#different-official-lists) distinguish "
            "alloys, oxides, and higher-stage products. The links below are literal naming "
            "or obvious ingredients, including Nd and B in NdFeB. We leave steel and broad "
            "categories unassigned and include only ingredients on the 60-name list. "
            "This does not establish the upstream source, product specification or criticality "
            "of each ingredient. The two descriptions for the cadmium product differ.",
            "",
            "| Fiscal 2025 item | Mapped listed names |",
            "| --- | --- |",
            *[f"| {k} | {v.replace(' ', ', ') or '—'} |" for k, v in fy.items()],
            "",
            "The proposal combines zirconium and hafnium, omits rayon and changes the wording "
            "for the electrical steel and cadmium products. See the exact transcribed labels "
            "in [series.json](series.json) and [output values](materials.json).",
            "",
        ]
    ).replace(" * |", " ★ |")


def stages(keys):
    cases = read(HERE / "stages.json")
    pages = {r["page"] for r in keys["screens"] if r["page"]} | {54}
    reviewed = {}
    for page, chapter, production, substitution in cases:
        if page in reviewed or not production or not substitution:
            raise ValueError("Missing or duplicate USGS assessment")
        reviewed[page] = chapter, production, substitution
    if pages != reviewed.keys() or len(cases) != 43:
        raise ValueError("Review all material stages")
    return reviewed


def chapters(keys):
    result = [
        "# Where production and substitution can differ",
        "",
        "Read each row with the [form and import table](ledger.md) and "
        "[interpretation](minerals.md). "
        "The 43 chapter links include bauxite as an upstream check on aluminum. The two [energy "
        "inputs](minerals.md#energy) use separate evidence. These are our readings of the USGS "
        "2025 domestic production sections and the substitutes paragraph on each following page. "
        "A reported count applies to the stage and unit named. Several routes can have overlapping "
        "ownership. Any suggested alternate still needs qualification for the intended use.",
        "",
        "| USGS chapter | Domestic scope in 2025 | What could replace it? |",
        "| --- | --- | --- |",
    ]
    for p, (label, dom, sub) in stages(keys).items():
        result.append(f"| [{label}]({REPORT}#page={p}) | {dom} | {sub} |")
    return "\n".join(result) + "\n"


def check_pages(root, keys):
    pdf = PdfReader(root / "mcs2026.pdf")
    for p, (label, _, _) in stages(keys).items():
        body = norm(pdf.pages[p - 1].extract_text()).lower()
        tail = norm(pdf.pages[p].extract_text()).lower()
        first = {"Natural": "graphite", "Seven": "heavy", "Rare": "rare earths"}.get(
            label.split()[0], label.split()[0].lower()
        )
        if (
            first not in body[:288]
            or "domestic production and use" not in body
            or "substitutes:" not in tail
        ):
            raise ValueError(f"Review MCS page {p}")
        if p == 162 and not ("100%" in body and "reliant" in body):
            raise ValueError("Review rubidium")
