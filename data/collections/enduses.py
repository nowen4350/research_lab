"""USGS historical end uses and independent Minerals Yearbook series."""

import json
import re
from pathlib import Path

import openpyxl
import pyarrow as pa

WORKBOOK = "https://pubs.usgs.gov/of/2015/1163/ofr20151163_tables1-77.xlsx"
YEARBOOK = "https://www.sciencebase.gov/catalog/file/get/6899fa60d4be02504d348b4f?name="


def groups(source):
    series = {}
    for key in ("production", "consumption", "capacity"):
        name = f"USGS_MYB_CML-Data_{key.title()}_2025-08-22.csv"
        series[key] = source(
            YEARBOOK + name,
            {
                key: (
                    "commodity IS NOT NULL AND country IS NOT NULL "
                    "AND year::INT BETWEEN 2017 AND 2023"
                )
            },
            name,
            transport="plain",
            reader="yearbook",
        )
    return {
        "yearbook-v1": series,
        "enduses-v1": {
            "workbook": source(
                WORKBOOK,
                {
                    "source_rows": "sheet IS NOT NULL AND row_no>0 AND json_valid(cells)",
                    "end_uses": "end_use IS NOT NULL AND code_raw IS NOT NULL",
                    "industry_links": "regexp_full_match(code, '[0-9]{2,6}')",
                },
                reader="enduses",
            )
        },
    }


def codes(raw):
    if raw == "3314(14-92)":  # Mica. Preserve the range on the source row.
        return []
    if not re.fullmatch(r"[0-9]{2,6}(?:\s*,\s*[0-9]{2,6})*", raw):
        raise ValueError(f"Unexpected NAICS expression {raw!r}")
    return sorted({part.strip() for part in raw.split(",")})


def tables(sheets):
    rows, uses, links = [], [], []
    for sheet in sheets:
        header = False
        for number, values in enumerate(sheet.values, 1):
            if all(v is None for v in values):
                continue
            key = dict(sheet=sheet.title, row_no=number)
            rows.append(dict(**key, cells=json.dumps(values)))
            if values[1] is None:
                continue
            raw = str(values[1]).strip()
            if raw == "NAICS" and not header:
                header = True
                continue
            if not header or not values[0]:
                raise ValueError(f"Unexpected layout at {key}")
            uses.append(dict(**key, end_use=values[0], code_raw=raw))
            links.extend(dict(**key, code=code) for code in codes(raw))
        if not header:
            raise ValueError(f"Missing NAICS header in {sheet.title}")
    return {"source_rows": rows, "end_uses": uses, "industry_links": links}


def materialize(db, key, archive, source, scratch):
    if source.reader == "yearbook":
        path = Path(scratch) / "yearbook.csv"
        path.write_text(archive.read(source.member).decode("cp1252"), encoding="utf8")
        db.read_csv(str(path), header=True, all_varchar=True).create(key)
        return
    with open(archive.filename, "rb") as stream:
        book = openpyxl.load_workbook(stream, read_only=True, data_only=True)
        try:
            # Table 1 summarizes the following commodity sheets.
            if len(book.sheetnames) != 77 or not book.sheetnames[0].startswith("T1"):
                raise ValueError("Unexpected USGS workbook")
            for name, records in tables(book.worksheets[1:]).items():
                db.from_arrow(pa.Table.from_pylist(records)).create(name)
        finally:
            book.close()
