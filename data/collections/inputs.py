"""Benchmark industry purchases, representative energy systems and mine statistics."""

import io
import re
from collections import Counter
from pathlib import Path

import openpyxl
import pyarrow as pa

CENSUS = "https://www.census.gov/naics/2017NAICS/2-6%20digit_2017_Codes.xlsx"
EMPD = "https://apps.openei.org/EMPD/public/zip/empd-v1.0.csv.zip"
MSHA = "https://arlweb.msha.gov/OpenGovernmentData/DataSets/Mines.zip"
SHEETS = {
    "purchases": ("Use_SUT_Framework_2017_DET.xlsx", 5),
    "supply": ("Supply_2017_DET.xlsx", 5),
    "requirements": ("IxI_TR_2017_PRO_DET.xlsx", 4),
}
ENERGY = {
    "current_material_quantity_per_turbine": "kg_per_turbine::DOUBLE>=0",
    "current_material_quantity_per_plant": "kg_per_plant::DOUBLE>=0",
    "subassembly_material_fraction": "material_type_id IS NOT NULL",
    "material_use": "material_type_id IS NOT NULL",
    "data_source": "id IS NOT NULL",
    "source_summary": "material_type_id IS NOT NULL",
    "annual_material_quantity_by_subassembly_and_type": "year IS NOT NULL",
}


def groups(source, bea_url):
    return {
        "production-v1": {
            "bea": source(
                bea_url,
                {
                    "flows": "series IS NOT NULL",
                    "industries": "industry IS NOT NULL",
                    "prefixes": "prefix IS NOT NULL",
                },
                reader="benchmark",
            ),
            "naics": source(
                CENSUS, {"naics": "length(code)=6", "crosswalk": "matches>=0"}, reader="codes"
            ),
        },
        "energy-materials-v1": {
            "energy": source(
                EMPD, {**ENERGY, "excluded_plant_rows": "kg_per_plant::DOUBLE<0"}, reader="energy"
            )
        },
        "mines-v1": {"mines": source(MSHA, {"mine_counts": "records>0"}, reader="mine_counts")},
    }


def expand(rule):
    """Expand shortened ranges such as 11111-2 only to candidate prefixes."""
    if rule in ("23*", "n.a."):
        return []
    result = []
    for part in rule.split(","):
        start, _, suffix = part.strip().partition("-")
        end = start[: -len(suffix)] + suffix if suffix else start
        if (
            not all(re.fullmatch(r"[0-9]{2,6}", x) for x in (start, end))
            or not 0 <= int(end) - int(start) < 100
        ):
            raise ValueError(f"Unknown BEA rule {rule}")
        result.extend(str(i) for i in range(int(start), int(end) + 1))
    return result


def codes(db, archive):
    with open(archive.filename, "rb") as f:
        book = openpyxl.load_workbook(f, read_only=True, data_only=True)
        rows = [
            (str(r[1]), r[2]) for r in book.active.values if re.fullmatch("[0-9]{6}", str(r[1]))
        ]
        book.close()
    if len(rows) != 1057 or len(dict(rows)) != len(rows):
        raise ValueError("Unexpected 2017 Census code list")
    db.from_arrow(pa.table({"code": [r[0] for r in rows], "title": [r[1] for r in rows]})).create(
        "naics"
    )


def benchmark(db, archive):
    industries = None
    for series, (member, header) in SHEETS.items():
        book = openpyxl.load_workbook(
            io.BytesIO(archive.read(member)), read_only=True, data_only=True
        )
        rows = list(book["2017"].values)
        ids = [str(x) for x in rows[header][2:404]]
        inputs = rows[header + 1 : header + 403]
        if len(set(ids)) != 402 or len({r[0] for r in inputs}) != 402:
            raise ValueError("Unexpected benchmark dimensions")
        if series == "purchases":
            industries = ids
            mapping = {str(r[3]): str(r[6]).strip() for r in book["NAICS Codes"].values if r[3]}
            totals = {r[0]: r for r in rows if r[0] in ("T005", "T018")}
            db.from_arrow(
                pa.table(
                    dict(
                        industry=ids,
                        title=rows[header - 1][2:404],
                        rule=[mapping[i] for i in ids],
                        intermediate_m=totals["T005"][2:404],
                        output_m=totals["T018"][2:404],
                    )
                )
            ).create("industries")
            pairs = [(i, p) for i in ids for p in expand(mapping[i])]
            db.from_arrow(
                pa.table(dict(industry=[i for i, p in pairs], prefix=[p for i, p in pairs]))
            ).create("prefixes")
        if industries != ids or (series == "requirements" and [str(r[0]) for r in inputs] != ids):
            raise ValueError("Misaligned BEA industry axes")
        values = [v for r in inputs for v in r[2:404]]
        table = pa.table(
            dict(
                series=[series] * len(values),
                input_code=[str(r[0]) for r in inputs for _ in ids],
                input_title=[r[1] for r in inputs for _ in ids],
                industry=ids * len(inputs),
                amount=pa.array(
                    [v if isinstance(v, (int, float)) else None for v in values], type=pa.float64()
                ),
                flag=pa.array(
                    [v if isinstance(v, str) else None for v in values], type=pa.string()
                ),
            )
        )
        if series == "purchases":
            db.from_arrow(table).create("flows")
        else:
            db.from_arrow(table).insert_into("flows")
        book.close()


def mine_counts(db, archive):
    fields = ["STATE", "CURRENT_MINE_TYPE", "CURRENT_MINE_STATUS", "PRIMARY_SIC_CD", "PRIMARY_SIC"]
    counts = Counter()
    with archive.open("Mines.txt") as f:
        header = f.readline().decode("ascii").strip().split("|")
        select = [header.index(k) for k in fields]
        for line in f:
            row = line.rstrip(b"\r\n").split(b"|")
            if len(row) != len(header):
                raise ValueError("Unexpected MSHA column count")
            counts[tuple(row[i].strip(b'"').decode("ascii") or None for i in select)] += 1
    db.from_arrow(
        pa.Table.from_pylist(
            [dict(zip(fields, k, strict=True), records=v) for k, v in counts.items()]
        )
    ).create("mine_counts")


def materialize(db, archive, reader, scratch):
    if reader == "codes":
        codes(db, archive)
    elif reader == "benchmark":
        benchmark(db, archive)
    elif reader == "mine_counts":
        mine_counts(db, archive)
    else:
        for table in ENERGY:
            path = Path(scratch) / "energy.csv"
            path.write_bytes(archive.read(f"rempd.csv/{table}.20230714112607.csv"))
            db.read_csv(str(path), header=True, all_varchar=True).create(table)

        quarantine(db)


def quarantine(db):
    db.execute("""CREATE TABLE excluded_plant_rows AS SELECT *
        FROM current_material_quantity_per_plant WHERE kg_per_plant::DOUBLE < 0""")
    db.execute("DELETE FROM current_material_quantity_per_plant WHERE kg_per_plant::DOUBLE < 0")


def crosswalk(db):
    db.execute("""CREATE TABLE crosswalk AS
        WITH pairs AS (
            SELECT DISTINCT code, industry FROM naics LEFT JOIN prefixes
            ON starts_with(code,prefix)
        )
        SELECT code,industry,count(industry) OVER (PARTITION BY code) AS matches
        FROM pairs""")
