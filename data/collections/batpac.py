"""Reference component coefficients in the public BatPaC v5.0 manual, table 7.1."""

import io

import pyarrow as pa
from pypdf import PdfReader


def groups(source):
    return {
        "batpac-manual-v1": {
            "manual": source(
                "https://publications.anl.gov/anlpubs/2022/07/176234.pdf",
                {"bmu_components": "reference_usd>0 AND volume_basis>0 AND vehicle_multiplier=1"},
                "manual.pdf",
                transport="plain",
                reader="batpac",
            )
        }
    }


def components(page):
    if "Table 7.1. Reference costs and amounts" not in page:
        raise ValueError("Missing BatPaC table 7.1")
    rows = []
    for line in page.split("(Mvehicle)")[-1].strip().splitlines():
        name, price, volume, power, fixed, per, offset, multiplier = line.rsplit(None, 7)
        rows.append(
            dict(
                component=name,
                reference_usd=float(price),
                volume_basis=int(volume.replace(",", "")),
                p_value=float(power),
                fixed=int(fixed),
                per_asic=float(per),
                asic_offset=int(offset),
                vehicle_multiplier=int(multiplier),
            )
        )
    if len({r["component"] for r in rows}) != 29 or len(rows) != 29:
        raise ValueError("Unexpected battery component count")
    return rows


def materialize(db, archive, source):
    page = PdfReader(io.BytesIO(archive.read(source.member))).pages[101]
    db.from_arrow(pa.Table.from_pylist(components(page.extract_text()))).create("bmu_components")
