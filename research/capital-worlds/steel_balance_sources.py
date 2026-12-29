"""Read hash-locked public reports privately. PDF page numbers count the cover as one."""

import json
import re
from functools import cache
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader
from steel_balance_trade import inherited
from trade_forecast_data import check

HERE = Path(__file__).resolve().parent
OLD = Path("trade-forecast/forms/input")
ARCHIVE = "trade-forecast/v1/input/steel_hist.html"
NEW = Path("steel-balance/v1/input")
FINAL = ("2020", "2021", "2022", "2022H1", "2023H1")
REVIEW = ("2021", "2022", "2023")


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pins():
    ledger = json.loads((HERE / "steel_balance_inputs.json").read_text())
    old = ledger["inherited"]
    ledger_path = HERE / old["ledger"]
    check(digest(ledger_path) == old["sha256"], "Reference ledger changed")
    docs = json.loads(ledger_path.read_text())["documents"]
    index_path = HERE / old["index"]
    check(
        digest(index_path) == old["index_sha256"] and Path(ARCHIVE).name == old["index_file"],
        "Catalog ledger changed",
    )
    index = json.loads(index_path.read_text())["documents"]
    rec = ledger["transcription"]
    letter = ledger["letter_review"]
    check(set(ledger["documents"]) == set(ledger["retrieved_utc"]), "Missing retrieval receipt")
    return {
        ARCHIVE: index[old["index_file"]][1],
        str(NEW / rec["file"]): rec["sha256"],
        str(NEW / letter["file"]): letter["sha256"],
        str(NEW / letter["reader_file"]): letter["reader_sha256"],
        **{str(OLD / n): docs[n][1] for n in inherited()},
        **{str(NEW / n): v[1] for n, v in ledger["documents"].items()},
    }


def verify(root):
    paths = pins()
    for key, expected in paths.items():
        check(digest(root / key) == expected, f"Wrong input digest {key}")
    archive = (root / ARCHIVE).read_text()
    unlinked = {
        Path(key).name[13:17]
        for key in paths
        if Path(key).match("steelf-excel_*.zip") and Path(key).name not in archive
    }
    check(unlinked == {"1412", "1602", "1708", "2003"}, "Check catalog gaps")
    return len(paths)


def compact(s):
    return " ".join(s.split())


def number(x):
    check(re.fullmatch(r"\d{1,3}(?:,\d{3})*|\d+", x), f"Expected an integer, saw {x!r}")
    return int(x.replace(",", ""))


def readings(s, key, n, cast=number):
    """Require exactly one row with a known width. Suppression never becomes zero."""
    rows = [
        compact(line)[len(key) :].split()
        for line in s.splitlines()
        if compact(line).startswith(key + " ")
    ]
    check(len(rows) == 1 and len(rows[0]) == n, f"Missing or ambiguous row {key}")
    return [cast(x) for x in rows[0]]


def require(s, *anchors):
    text = compact(s)
    for anchor in anchors:
        check(anchor in text, f"Missing source locator {anchor!r}")


def pages(path):
    reader = PdfReader(path)

    @cache
    def page(n):
        return reader.pages[n - 1].extract_text().strip()

    return page


def c1(text, header, n):
    """Parse quantity rows only. For redacted amounts retain the published directions."""
    require(text, "Table C-1", header)
    m = n - 1 if n == 5 else n

    def get(section, field):
        check(text.count("\n" + section + "\n") == 1, f"Unknown section {section}")
        block = text.split("\n" + section + "\n")[1]
        # Do not let a missing quantity fall through to the value table or next origin.
        block = re.split(r"(?m)^[^\n]+:[ \t]*$", block, maxsplit=1)[0]
        matches = [x for x in block.splitlines() if x.startswith(field + "..")]
        check(len(matches) == 1, f"Bad C-1 row {section} {field}")
        line = matches[0]
        fields = re.split(r"\.{2,}", line)[-1].split()
        check(len(fields) == n + m, f"Bad C-1 row {section} {field}")
        signs = []
        for x in fields[n:]:
            check(x[0] in "▲▼", f"Unknown direction {x}")
            signs.append("+" if x[0] == "▲" else "-")
        values = fields[:n]
        result = None if values == ["***"] * n else [number(x) for x in values]
        if result is not None:
            pairs = [(2, 0), (1, 0), (2, 1)] + ([(4, 3)] if n == 5 else [])
            for (i, j), direction in zip(pairs, signs, strict=True):
                check(
                    (result[i] - result[j]) * (1 if direction == "+" else -1) > 0,
                    "Inconsistent quantity and arrow",
                )
        return "".join(signs), result

    us = "U.S. producers':"
    sections = {
        "market": ("U.S. consumption quantity:", "Amount"),
        "imports_delivered": ("All import sources:", "Quantity"),
        "importer_inventory": ("All import sources:", "Ending inventory quantity"),
        "capacity": (
            us,
            ("Average" if "Jan-Sep" in header else "Practical") + " capacity quantity",
        ),
        "production": (us, "Production quantity"),
        "domestic_delivered": ("U.S. shipments:", "Quantity"),
        "exports": ("Export shipments:", "Quantity"),
        # This producer row follows exports, across a page break in 5507.
        "producer_inventory": ("Export shipments:", "Ending inventory quantity"),
    }
    if n == 5:
        sections["china_delivered"] = ("China:", "Quantity")
    rows = {k: get(*spec) for k, spec in sections.items()}
    return ({k: v[0] for k, v in rows.items()}, {k: v[1] for k, v in rows.items() if v[1]})


def grades(text, product):
    """Only the first block in G-1/G-2 has the US quantity in the fourth column."""
    part = text.split("Table continued.")[0]
    require(part, f"Table G-{product}", "quantity in short tons", "U.S. price U.S. quantity")
    result = []
    for row in part.splitlines():
        if re.match(r"^20\d\d Q", row):
            x = row.split()
            i = len(result)
            check(len(x) == 10 and x[0:2] == [str(2020 + i // 4), f"Q{i % 4 + 1}"], "Quarter drift")
            result.append(None if x[3] == "***" else number(x[3]))
    check(len(result) == 14, "Truncated grade table")
    return result


def surveys(folder):
    end = pages(folder / "pub5492.pdf")
    interim = pages(folder / "pub5413.pdf")
    japan = pages(folder / "pub5507.pdf")

    def directions(p, indices, header, n):
        return c1("\n".join(p(i) for i in indices), header, n)

    early, _ = directions(interim, [311, 312], "Jan-Sep Item 2019 2020 2021 2021 2022", 5)
    final, f_values = directions(end, [385, 386], "Jan-Jun Item 2020 2021 2022 2022 2023", 5)
    review, r_values = directions(
        japan, [253, 254], "Item 2021 2022 2023 2021-23 2021-22 2022-23", 3
    )
    for i in (206, 244, 357, 392):
        require(end(i), "Quantity in short tons", "2020 2021 2022 Jan-Jun 2022 Jan-Jun 2023")
    require(end(206), "Table IV-2", "U.S. imports, by source")
    require(end(244), "Table IV-16", "Apparent U.S. consumption")
    require(end(357), "Table VII-30", "U.S. importers’ inventories")
    require(end(392), "Table D-2", "from China", "consumption data series")
    hts = {x.replace(".", "") for x in re.findall(r"\b\d{4}\.\d{2}\.\d{4}\b", end(392))}
    inbound = readings(end(206), "All import sources Quantity", 5)
    delivered = readings(end(244), "All import sources Quantity", 5)
    stocks = readings(end(357), "Inventories quantity All", 5)
    check(
        f_values == {"imports_delivered": delivered, "importer_inventory": stocks},
        "Final C-1 cross-check",
    )
    ix = compact(end(357)).split("Inventories quantity All ")[-1]
    ratios = []
    for key in (
        "Ratio to imports All",
        "Ratio to U.S. shipments of imports All",
        "Ratio to total shipments of imports All",
    ):
        check(ix.count(key) == 1, "Missing physical ratio")
        fields = ix.split(key)[-1].split()[:5]
        check(all(re.fullmatch(r"\d+\.\d", x) for x in fields), "Ratio precision")
        ratios.append([int(x.replace(".", "")) for x in fields])
    require(japan(112), "Table I-12", "Quantity in short tons", "Source Measure 2021 2022 2023")
    national = readings(japan(112), "All sources Quantity", 3)
    check(r_values == {"market": national}, "Review C-1 cross-check")
    require(end(108), "2020 2021 2022 Jan-June 2023")
    purchases = readings(end(108), "All product types Quantity", 4)
    check(purchases == readings(end(109), "All widths Quantity", 4), "Purchaser totals disagree")
    require(end(257), "Year Sought more Sought less No change")
    requests = [readings(end(257), str(y), 3) for y in range(2020, 2024)]
    require(end(258), "unrelated U.S.", "75–95 lbs.", "55–65 lbs.", "less than 41 inches")
    for i in (3, 4):
        check(grades(end(426 + i), i) == [None] * 14, "Check newly available chromium series")
    return dict(
        directions={"preliminary": early, "final": final, "review": review},
        inbound=inbound,
        delivered=delivered,
        stocks=stocks,
        ratios=ratios,
        national=national,
        purchases=purchases,
        requests=requests,
        china_d2=readings(end(392), "All duty statuses Quantity", 5),
        hts=hts,
        single=grades(end(427), 1),
        double=grades(end(428), 2),
    )


def customers(folder):
    report = pages(folder / "steel23.pdf")
    left = report(126).split("Steel Shipments by Market - USSE")[0]
    require(left, "North American Facilities", "Thousands of net tons", "2023 2022 2021 2020 2019")
    require(report(60), "In 2022", "idled", "Tin Line #5", "Tin Line #6")
    us = {
        k: readings(left, label, 5)[::-1]
        for k, label in (
            ("packaging", "Containers and packaging"),
            ("transport", "Transportation and automotive (b)"),
            ("all", "Total"),
        )
    }
    require((folder / "stats.html").read_text(), "98 percent", "domestic can shipments")
    cans = pages(folder / "food.pdf")(1)
    require(cans, "Billions of Cans", "Human Consumption Pet Total Food")

    def millions(s):
        check(re.fullmatch(r"\d+\.\d{3}", s), "Expected billions")
        return int(s.replace(".", ""))

    units = {}
    for year in range(2014, 2024):
        data = readings(cans, str(year), 13, str)
        human, pet, total = map(millions, data[-3:])
        units[str(year)] = [human, pet, total]
    brief = pages(folder / "cmi.pdf")
    require(brief(19), "Weirton", "75,000 tons for delivery in 2022", "5,000 ton")
    require(brief(20), "7,500 tons", "September 2021")
    require(brief(68), "7,500 (rather than 75,000)", "alternative suppliers")
    issuer = pages(folder / "silgan23.pdf")
    segment = "".join(issuer(43).lower().split())
    require(
        segment,
        "metalcontainerssegment",
        "unitvolumesofapproximatelysevenpercent",
        "customerdestocking",
        "unitvolumesofapproximatelyelevenpercent",
        "pre-buy",
    )
    return us, units, (75000, 7500)
