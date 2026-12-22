"""Harvard Growth Lab Dataverse releases. Pin the original files before ZIP compression."""

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

BASE = "https://dataverse.harvard.edu/api/access/datafile/"


def files():
    return json.loads(Path(__file__).with_name("atlas-files.json").read_bytes())


def pack(stream, path, record):
    digest = hashlib.md5()
    size = 0
    with (
        ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=1) as archive,
        archive.open(record["name"], "w", force_zip64=True) as out,
    ):
        while block := stream.read(2**20):
            size += len(block)
            if size > record["size"]:
                raise ValueError("Atlas file exceeds its published size")
            digest.update(block)
            out.write(block)
    if size != record["size"] or digest.hexdigest() != record["md5"]:
        raise ValueError(f"Dataverse content changed for {record['name']}")


def download(path, source):
    rec = dict(name=source.member, **files()[source.member])
    with urlopen(
        Request(source.url, headers={"User-Agent": "ResearchLab/1.0 (public data archiver)"}),
        timeout=300,
    ) as response:
        pack(response, path, rec)


def collection(name, record):
    if name.startswith("hs92_country_country_product_year_6"):
        return "atlas-bilateral-v1"
    if record["doi"] == "DVN/6AADMR":
        return "atlas-conversions-v1"
    if record["doi"] == "DVN/NDDMSN":
        return "atlas-services-v1"
    return "atlas-v1"


def groups(source):
    groups = {}
    for name, record in files().items():
        group = collection(name, record)
        key = name.removesuffix(".csv").replace("hs92_country_country_product_year_6_", "trade_")
        if key == "hs92_to_sitc3":
            # The published CSV lacks its source column. Keep the rows apart from usable maps.
            key = "incomplete_hs92_to_sitc3"
        if group == "atlas-conversions-v1":
            check = "isfinite(weight) AND weight>=0"
        elif key.startswith("trade_"):
            _, start, stop = key.split("_")
            check = f"year BETWEEN {start} AND {stop} AND length(product_hs92_code)=6"
        elif key.startswith("hs92_") and "_year" in key:
            check = "year BETWEEN 1995 AND 2024"
        elif key.startswith("services_") and "_year" in key:
            check = "year BETWEEN 1980 AND 2024"
        elif key.endswith("_dictionary"):
            check = "column_name IS NOT NULL"
        elif key.startswith("product_"):
            check = "product_id IS NOT NULL"
        elif key == "top_edges_hs92":
            check = "product_hs92_code_source IS NOT NULL AND product_hs92_code_target IS NOT NULL"
        elif key == "umap_layout_hs92":
            check = "product_hs92_code IS NOT NULL"
        else:
            check = "country_id IS NOT NULL"
        url = BASE + str(record["id"])
        if name == "hs92_hs96.csv":
            url += "?format=original"
        groups.setdefault(group, {})[key] = source(
            url,
            {key: check},
            name,
            reader="atlas",
            transport="atlas",
            max_bytes=record["size"] + 1_000_000,
        )
    return groups


def materialize(db, key, archive, source, scratch):
    db.execute("SET memory_limit='2GB'")
    record = files()[source.member]
    if (
        archive.namelist() != [source.member]
        or archive.getinfo(source.member).file_size != record["size"]
    ):
        raise ValueError("Wrong Atlas member or size")
    path = Path(scratch) / "atlas.csv"
    digest = hashlib.md5()
    with archive.open(source.member) as stream, path.open("wb") as target:
        while block := stream.read(2**20):
            digest.update(block)
            target.write(block)
    if digest.hexdigest() != record["md5"]:
        raise ValueError("Wrong Dataverse file digest")
    # Numeric-looking classifications like 0101 must retain their leading zeros.
    data = db.read_csv(str(path), header=True, delimiter=",", quotechar='"', all_varchar=True)
    integers = {
        "year",
        "product_id",
        "country_id",
        "partner_country_id",
        "export_value",
        "import_value",
    }
    metrics = {
        "export_rca",
        "distance",
        "cog",
        "eci",
        "coi",
        "pci",
        "weight",
        "global_market_share",
        "growth_proj",
        "eci_sitc",
        "eci_hs92",
        "eci_hs12",
        "product_space_x",
        "product_space_y",
    }
    fields = []
    for col in data.columns:
        if col in integers or col in metrics:
            kind = "BIGINT" if col in integers else "DOUBLE"
            fields.append(f'"{col}"::{kind} AS "{col}"')
    if fields:
        data = data.project("* REPLACE (" + ", ".join(fields) + ")")
    data.create(key)
