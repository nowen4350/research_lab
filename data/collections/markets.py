"""Pharmacy, devices and industrial indicators. Retain provider identifiers as text."""

import json
import shutil
from pathlib import Path

import openpyxl
import pyarrow as pa

DEVICES = {
    "listing_roles": "listing_estabtypes",
    "listing_codes": "Listing_PCD",
    "listing_names": "Listing_Proprietary_Name",
    "operators": "Owner_Operator",
    "establishments": "Registration",
    "listings": "registration_listing",
    "role_types": "estabtypes",
    "manufacturers": "Manu_ID_by_Imp",
    "importers": "Reg_Imp_ID_by_Manu",
}
DEVICE_KEYS = {
    "listing_roles": "REG_KEY",
    "listing_codes": "key_val",
    "listing_names": "key_val",
    "operators": "REG_KEY",
    "establishments": "REG_KEY",
    "listings": "REG_KEY",
    "role_types": "role_id",
    "manufacturers": "KEY_VAL",
    "importers": "KEY_VAL",
}
GUDID = {
    "devices": "device",
    "identifiers": "identifiers",
    "device_codes": "productCodes",
    "submissions": "premarketSubmissions",
}
M3 = ("shipments", "orders", "unfilled", "inventories")
DRUGS = {"products": "products", "patents": "patent", "exclusivity": "exclusivity"}


MEDICAID = {
    "nadac2024": "https://download.medicaid.gov/data/nadac-national-average-drug-acquisition-cost-12-25-2024.csv",
    "sdud2024": "https://download.medicaid.gov/data/sdud2024_updated11242026.csv",
    "nadac2025": "https://download.medicaid.gov/data/nadac-national-average-drug-acquisition-cost-12-31-2025.csv",
    "sdud2025": "https://download.medicaid.gov/data/sdud2025_updated11242026.csv",
}


def groups(source):
    def file(url, key, condition):
        return source(
            url,
            {key: condition},
            key + ".csv",
            transport="csv_stream",
            reader="market",
            max_bytes=750_000_000,
        )

    return {
        "medicaid-v1": {k: file(url, k, "length(NDC)=11") for k, url in MEDICAID.items()},
        "device-registry-v1": {
            k: source(
                "https://www.accessdata.fda.gov/premarket/ftparea/" + v + ".zip",
                {k: DEVICE_KEYS[k] + " IS NOT NULL"},
                reader="market",
            )
            for k, v in DEVICES.items()
        },
        "gudid-v1": {
            "gudid": source(
                "https://accessgudid.nlm.nih.gov/release_files/download/AccessGUDID_Delimited_Full_Release_20261201.zip",
                {k: "PrimaryDI IS NOT NULL" for k in GUDID},
                reader="market",
                transport="stream",
                max_bytes=600_000_000,
            )
        },
        "drugs-v1": {
            "orange": source(
                "https://www.fda.gov/media/76860/download?attachment",
                {k: "Appl_No IS NOT NULL" for k in DRUGS},
                reader="market",
            ),
            "ndc": source(
                "https://download.open.fda.gov/drug/ndc/drug-ndc-0001-of-0001.json.zip",
                {"ndc": "product_ndc IS NOT NULL", "packages": "package_ndc IS NOT NULL"},
                reader="market",
            ),
        },
        "m3-v1": {
            k: source(
                "https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/"
                f"naics/naics{suffix}p.xlsx",
                {k: "series IS NOT NULL AND month BETWEEN 1 AND 12"},
                reader="market",
            )
            for k, suffix in zip(M3, ("vs", "no", "uo", "inv"), strict=True)
        },
    }


def matrix(db, key, archive):
    with open(archive.filename, "rb") as stream:
        book = openpyxl.load_workbook(stream, read_only=True, data_only=True)
        try:
            rows = []
            for series, year, *months in book.active.values:
                if len(months) != 12 or not isinstance(year, int):
                    raise ValueError("M3 layout changed")
                for i, value in enumerate(months, 1):
                    rows.append(
                        dict(
                            series=series,
                            year=year,
                            month=i,
                            raw=None if value is None else str(value),
                        )
                    )
            db.from_arrow(pa.Table.from_pylist(rows)).create(key)
        finally:
            book.close()


def materialize(db, key, archive, scratch):
    path = Path(scratch) / "market.txt"
    if key.startswith(("sdud", "nadac")):
        with archive.open(key + ".csv") as f, path.open("wb") as out:
            shutil.copyfileobj(f, out)
        db.read_csv(str(path), header=True, all_varchar=True, delimiter=",", quotechar='"').create(
            key
        )
        return
    if key in M3:
        return matrix(db, key, archive)
    if key == "ndc":
        with archive.open(archive.namelist()[0]) as f:
            data = json.load(f)
        products, packages = [], []
        for r in data["results"]:
            packages.extend(dict(product_ndc=r["product_ndc"], **p) for p in r.get("packaging", []))
            products.append(
                {
                    k: json.dumps(r.get(k)) if k in ("active_ingredients", "openfda") else r.get(k)
                    for k in (
                        "product_ndc",
                        "brand_name",
                        "generic_name",
                        "labeler_name",
                        "application_number",
                        "dosage_form",
                        "active_ingredients",
                        "openfda",
                        "marketing_start_date",
                        "marketing_end_date",
                    )
                }
            )
        if len(products) != data["meta"]["results"]["total"]:
            raise ValueError("Incomplete NDC snapshot")
        for name, records in (("ndc", products), ("packages", packages)):
            db.from_arrow(pa.Table.from_pylist(records)).create(name)
        return
    files = GUDID if key == "gudid" else DRUGS if key == "orange" else {key: DEVICES[key]}
    for table, stem in files.items():
        with archive.open(stem + ".txt") as f, path.open("wb") as out:
            if key in DEVICES:
                if key == "role_types":
                    out.write(b"role_id|description|label\r\n")
                for line in f:
                    if key == "establishments" and line.count(b"|") == 15:
                        # Embedded separators make the name/address ambiguous. Preserve both keys
                        # and the last five geographic fields. The untouched ZIP retains the line.
                        cells = line.split(b"|")
                        line = b"|".join(cells[:7] + [b"", b"", b""] + cells[-5:])
                    out.write(line.decode("cp1252").encode())
            else:
                shutil.copyfileobj(f, out)
        options = dict(
            header=True, all_varchar=True, delimiter="~" if key == "orange" else "|", quotechar=""
        )
        db.read_csv(str(path), **options).create(table)
