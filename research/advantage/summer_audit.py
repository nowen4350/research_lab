"""Second extraction of the calendar findings. No imports from the main readers.

Only run on the digest-checked workbook and operator archives. Read Excel
dates directly and use SQL window functions on the original energy flows.
"""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from xml.etree import ElementTree
from zipfile import ZipFile

import duckdb

SHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def series(book, path, year):
    cells = ElementTree.fromstring(book.read(path)).find(SHEET + "sheetData")
    result = {}
    epoch = date(1899, 12, 30)
    start = (date(year, 6, 1) - epoch).days
    for row in cells:
        raw = {
            c.attrib["r"].rstrip("0123456789"): c.findtext(SHEET + "v")
            for c in row
            if c.get("t", "n") == "n" and c.find(SHEET + "v") is not None
        }
        # Identify the date by the numeric serial for this year instead
        # of relying on the column switch between the two vintages.
        candidates = [k for k, v in raw.items() if start <= Decimal(v) < start + 92]
        if not candidates:
            continue
        (col,) = candidates
        day = epoch + timedelta(days=int(raw[col]))
        kwh = Decimal(raw[chr(ord(col) + 1)]) * 1_000_000
        # Excel stores some tenths just above or below their decimal value.
        value = int(kwh.to_integral_value(rounding=ROUND_HALF_UP))
        if day in result or value % 100_000:
            raise ValueError("repeated date or different workbook precision")
        result[day] = value
    if len(result) != 92:
        raise ValueError("incomplete summer in XML")
    return sorted(result.items())


def audit_load(path, years):
    with ZipFile(path) as book:
        targets = {
            x.attrib["Id"]: x.attrib["Target"]
            for x in ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        }
        sheets = ElementTree.fromstring(book.read("xl/workbook.xml")).find(SHEET + "sheets")
        seen = set()
        for sheet in sheets:
            year = sheet.attrib["name"]
            source = targets[sheet.attrib[RID]].lstrip("/")
            dates = series(book, source if source.startswith("xl/") else "xl/" + source, int(year))
            vals = [v for _, v in dates]
            record = years[year]
            if (sum(vals), max(vals), sum(v for d, v in dates if d.month == 7)) != (
                record["P"]["order"],
                record["peak"],
                record["july"],
            ):
                raise ValueError("different workbook summary")
            available = {
                "S": [40560000] * 92,
                "P": [65400000] * 19 + [45600000] * 11 + [12000000] * 31 + [65400000] * 31,
            }
            for name, caps in available.items():
                gap = [v - c for v, c in zip(vals, caps, strict=True)]
                if sum(max(0, x) for x in gap) != record[name]["miss"]:
                    raise ValueError("different daily loss")
                # Both endpoints preserve the missed day count, so every
                # combination within one half of a reporting step does too.
                for delta in [-50_000, 50_000]:
                    if sum(x + delta > 0 for x in gap) != record[name]["failures"]:
                        raise ValueError("missed days sensitive to half-step errors")
            seen.add(year)
        if len(seen) != 7 or set(years) != seen:
            raise ValueError("different summer years")


def audit_border(root, upstream):
    sql = """with joined as (
        select a.periodFrom::date as day,
               a.value::decimal(20,3) * 1000 as available,
               b.value::decimal(20,3) * 1000 as receipt
        from read_csv(?,all_varchar=true) a join read_csv(?,all_varchar=true) b
          on a.periodFrom::date=b.periodFrom::date
        where a.periodFrom::date between date '2022-07-01' and date '2022-07-31'
          and a.indicator='Physical Flow' and b.indicator='Physical Flow'
    ), net as (
        select *,sum(receipt-available) over(order by day) gap from joined
    ), intervals as (
        select *,least(0,min(gap) over(order by day)) low from net
    )
    select count(*),count(distinct day),sum(available),sum(receipt),
        sum(greatest(0,receipt-available)),greatest(0,max(gap)),max(gap-low),
        count(*) filter(where available<receipt)
    from intervals"""
    with duckdb.connect(":memory:") as db:
        for key, file in [("entry_0", "baltic.csv"), ("exit_0", "exit.csv")]:
            row = db.execute(sql, [str(root / "conexus-entry.csv"), str(root / file)]).fetchone()
            fields = ["available", "order", "miss", "opening", "capacity", "failures"]
            if row != (31, 31, *(upstream[key][field] for field in fields)):
                raise ValueError("inconsistent border check " + key)
