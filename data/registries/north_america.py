"""Project only the needed columns. Keep IDs and codes as text."""

import csv
import gzip
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pyarrow as pa

FIELDS = {
    "tri": {
        0: "1. YEAR",
        1: "2. TRIFD",
        2: "3. FRS ID",
        3: "4. FACILITY NAME",
        5: "6. CITY",
        7: "8. ST",
        16: "17. STANDARD PARENT CO NAME",
        29: "30. PRIMARY NAICS",
        36: "37. CHEMICAL",
    },
    "npri": {
        0: "Year",
        1: "NPRI ID",
        2: "Company Name",
        3: "Facility Name",
        4: "City",
        8: "Province",
        19: "NAICS 6 Code",
        23: "Substance Name (English)",
    },
}


def reports(db, paths):
    for key, fields in FIELDS.items():
        encoding = "utf-8-sig" if key == "tri" else "latin-1"
        with gzip.open(paths[f"{key}-2024.csv.gz"], "rt", encoding=encoding, newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            if any(header[i].split(" / ")[-1] != field for i, field in fields.items()):
                raise ValueError(f"Changed {key} header")
            cols = (
                [
                    "year",
                    "facility_id",
                    "registry_id",
                    "facility",
                    "city",
                    "region",
                    "company",
                    "naics",
                    "substance",
                ]
                if key == "tri"
                else [
                    "year",
                    "facility_id",
                    "company",
                    "facility",
                    "city",
                    "region",
                    "naics",
                    "substance",
                ]
            )
            data = {c: [] for c in cols}
            for row in reader:
                if not row:
                    continue
                if len(row) != len(header) or row[0] != "2024" or not row[1].strip():
                    raise ValueError(f"Unexpected {key} report")
                for col, i in zip(cols, fields, strict=True):
                    data[col].append(row[i].strip() or None)
        db.from_arrow(pa.table(data)).create(key)


def frs(db, path):
    with ZipFile(path) as archive, TemporaryDirectory(dir="/dev/shm") as tmp:
        for table, member, projection in [
            (
                "facilities",
                "FACILITY",
                "registry_id,primary_name,city_name,state_code,site_type_name",
            ),
            (
                "industry",
                "NAICS",
                "registry_id,pgm_sys_acrnm,pgm_sys_id,naics_code,primary_indicator",
            ),
        ]:
            part = Path(tmp) / "part.csv"
            with archive.open(f"NATIONAL_{member}_FILE.CSV") as src, part.open("wb") as dst:
                shutil.copyfileobj(src, dst, 4 << 20)
            db.execute(
                f"""CREATE TEMP TABLE {table} AS SELECT {projection}
              FROM read_csv(?,header=true,all_varchar=true,delim=',',quote='"',escape='"',
              encoding='utf-8',max_line_size=8000000)""",
                [str(part)],
            )
