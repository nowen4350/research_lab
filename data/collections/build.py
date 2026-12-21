"""Create a disposable DuckDB file from the verified compressed release."""

import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
import openpyxl
import pyarrow as pa

from .fetch import DELTAS

TABLES = {
    "business": ("cbp23co.txt", ",", "fipstate || fipscty AS county_fips, *"),
    "points": (
        "2023_Gaz_zcta_national.txt",
        "\t",
        "GEOID AS zcta, INTPTLAT::DOUBLE AS latitude, INTPTLONG::DOUBLE AS longitude",
    ),
    "areas": (
        "areas.csv",
        "|",
        "GEOID_ZCTA5_20 AS zcta, GEOID_COUNTY_20 AS county_fips, AREALAND_PART::BIGINT AS land_m2",
    ),
    "health": ("health.csv", ",", "NULLIF(LocationID, '59') AS county_fips, *"),
}


def matrix(archive):
    for prefix, kind in [("IxI_TR", "requirements"), ("Supply_", "supply"), ("Use_", "use")]:
        (name,) = [
            n
            for n in archive.namelist()
            if n.startswith(prefix) and n.endswith("1997-2023_Summary.xlsx")
        ]
        book = openpyxl.load_workbook(
            io.BytesIO(archive.read(name)), read_only=True, data_only=True
        )
        rows = list(book["2023"].values)
        book.close()
        codes = rows[5][2:73]
        if len(set(codes)) != 71 or list(codes) != [r[0] for r in rows[7:78]]:
            raise ValueError(f"Unexpected matrix layout in {name}")
        for row in rows[7:78]:
            for i, code in enumerate(codes, 2):
                cell = row[i]
                yield dict(
                    series=kind,
                    row_code=str(row[0]),
                    row_name=row[1],
                    industry=str(code),
                    industry_name=rows[6][i],
                    raw=str(cell),
                    amount=float(cell) if isinstance(cell, (float, int)) else None,
                )


def logistics(db, archive, scratch):
    records = []
    for name in DELTAS:
        with ZipFile(io.BytesIO(archive.read(name))) as changes:
            base = "cage_code" if "CAGE" in name else "niin"
            for suffix in ("add", "chg", "del"):
                data = changes.read(f"IMD/TabDB/PUB_LOG/Temp/{base}.{suffix}")
                records.append((base, suffix, len(data.splitlines())))
                if base == "niin" and data:
                    source = Path(scratch) / suffix
                    source.write_bytes(data)
                    db.read_csv(str(source), header=False, columns={"niin": "VARCHAR"}).create_view(
                        "ids", replace=True
                    )
                    db.execute("INSERT INTO items SELECT ?, niin FROM ids", [suffix])
    db.executemany("INSERT INTO changes VALUES (?, ?, ?)", records)


def build(files, target, release):
    with TemporaryDirectory() as scratch, duckdb.connect(str(target), config={"threads": 2}) as db:
        db.execute("CREATE TABLE provenance AS SELECT ? AS release_id, 1 AS recipe", [release])
        db.execute("CREATE TABLE items (operation VARCHAR, niin VARCHAR)")
        db.execute("CREATE TABLE changes (series VARCHAR, operation VARCHAR, lines BIGINT)")
        for key, path in files.items():
            with ZipFile(path) as archive:
                if key == "bea":
                    db.from_arrow(pa.Table.from_pylist(list(matrix(archive)))).create("bea")
                elif key == "logistics":
                    logistics(db, archive, scratch)
                else:
                    member, sep, select = TABLES[key]
                    source = Path(scratch) / member
                    source.write_bytes(archive.read(member))
                    db.read_csv(str(source), delimiter=sep, header=True, all_varchar=True).project(
                        select
                    ).create(key)
        return check(db)


def check(db):
    checks = {
        "business": "length(county_fips)=5 AND naics IS NOT NULL AND est::INTEGER >= 0",
        "points": "length(zcta)=5 AND abs(latitude)<=90 AND abs(longitude)<=180",
        "health": "(length(county_fips)=5 OR LocationID='59') AND MeasureId IS NOT NULL",
        "areas": "length(zcta)=5 AND length(county_fips)=5",
        "bea": "amount IS NOT NULL",
        "items": "regexp_full_match(niin, '[0-9]{9}')",
        "changes": "lines>0",
    }
    counts = {}
    for table, predicate in checks.items():
        total, valid = db.execute(
            f"SELECT count(*), count(*) FILTER (WHERE {predicate}) FROM {table}"
        ).fetchone()
        if not valid or (table not in {"areas", "bea", "changes"} and total != valid):
            raise ValueError(f"{table} has {valid} valid rows of {total}")
        counts[table] = total
    counts["matched_counties"] = db.execute("""
        SELECT count(DISTINCT county_fips) FROM business JOIN health USING (county_fips)
        WHERE naics='------'
    """).fetchone()[0]
    if not counts["matched_counties"]:
        raise ValueError("No matching counties")
    return counts
