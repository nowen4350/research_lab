"""Census full concordances. Keep split rows and the scope of each revision."""

import io
import re

import openpyxl
import pyarrow as pa
import xlrd


def groups(source):
    result = {}
    for year in (2002, 2007, 2012):
        name = f"{year}_to_{year + 5}_NAICS.xls" + ("x" if year == 2012 else "")
        key = f"from_{year}"
        result[key] = source(
            "https://www.census.gov/naics/concordances/" + name,
            {key: "length(old_code)=6 AND length(new_code)=6"},
            name,
            transport="plain",
            reader="revision",
        )
    return {"naics-revisions-v1": result}


def rows(data, name):
    if name.endswith(".xlsx"):
        book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            return list(book.active.values)
        finally:
            book.close()
    with xlrd.open_workbook(file_contents=data) as book:
        sheet = book.sheet_by_index(0)
        return [sheet.row_values(i) for i in range(sheet.nrows)]


def code(cell):
    raw = str(cell).strip().removesuffix(".0")
    if not re.fullmatch("[0-9]{6}", raw):
        raise ValueError(f"Unexpected NAICS code {raw!r}")
    return raw


def materialize(db, key, archive, source):
    values = rows(archive.read(source.member), source.member)
    year = int(key[-4:])
    if any(str(y) not in str(values[2][i]) for i, y in [(0, year), (2, year + 5)]):
        raise ValueError("Unexpected concordance years")
    records = [
        dict(row_no=i, old_code=code(r[0]), old_scope=r[1], new_code=code(r[2]), new_title=r[3])
        for i, r in enumerate(values[3:], 4)
        if any(r)
    ]
    db.from_arrow(pa.Table.from_pylist(records)).create(key)
