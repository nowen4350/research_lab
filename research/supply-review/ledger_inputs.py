"""Checked projections of the public prime and subaward files. Keep rows in private storage."""

import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

from data.evidence import read

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "production-graph"))
from treasury_inputs import file_digest, ingest  # noqa: E402

PRIME = """
    trim(contract_transaction_unique_key) as action_id,
    nullif(trim(contract_award_unique_key),'') as award,
    action_date::DATE as signed_day, award_type_code AS form,
    trim(awarding_office_code) as office, trim(solicitation_identifier) as solicitation,
    nullif(trim(parent_award_id_piid),'') as vehicle,
    nullif(trim(parent_award_agency_id),'') as vehicle_agency,
    trim(modification_number) as modification,
    federal_action_obligation::DECIMAL(24,2) as obligation,
    trim(product_or_service_code) as psc, trim(naics_code) as industry,
    trim(recipient_uei) as uei, trim(recipient_parent_uei) as owner,
    recipient_name as label, recipient_parent_name as parent_label,
    trim(number_of_offers_received) as offers, extent_competed_code AS competed,
    country_of_product_or_service_origin_code as origin,
    contracting_officers_determination_of_business_size_code as size_class,
    transaction_description as detail, prime_award_base_transaction_description as base_detail
"""
SUB = """
    trim(prime_award_unique_key) as award, trim(prime_awardee_uei) as prime_uei,
    trim(subawardee_uei) as uei, trim(subawardee_parent_uei) as owner,
    subawardee_name as label, trim(subaward_number) as sub_no,
    subaward_action_date::DATE as signed_day, subaward_description as detail,
    subaward_amount::DECIMAL(24,2) as obligation
"""


def sources():
    data = HERE.parents[1] / "data" / "collections"
    records = {}
    for key in ("contracts", "subawards", "enduses", "minerals"):
        lock = read(data / f"{key}-v1.json")
        (entry,) = lock["sources"].values()
        records[key + ".zip"] = dict(entry, rows=lock["counts"].get(key))
    years = read(HERE.parent / "production-graph/years.json")
    for year in ("2024", "2026"):
        records[f"subawards{year[2:]}.zip"] = dict(years["years"][year], url=years["endpoint"])
    for y in ("2023", "2024"):
        records[f"contracts{y[2:]}.zip"] = read(HERE.parent / "continuity/earlier.json")[y]
    trade = read(HERE.parent / "reallocation/files.json")["documents"]
    for m in ("2312", "2412", "2512"):
        k = f"IMDB{m}.ZIP"
        records[k] = trade[k]
    extra = HERE / "inputs.json"
    if extra.exists():
        records.update(read(extra))
    return records


def verify(path, record):
    if path.stat().st_size != record["bytes"] or file_digest(path) != record["sha256"]:
        raise ValueError(f"Changed input {path.name}")


def connect(scratch):
    scratch.mkdir(exist_ok=True, parents=True)
    return duckdb.connect(
        config={
            "threads": 4,
            "memory_limit": "9GB",
            "temp_directory": str(scratch.resolve()),
            "preserve_insertion_order": False,
        }
    )


def projection(db, raw, cache, name):
    record = sources()[name]
    keys = {"contracts.zip": 2025, "subawards.zip": 2025}
    keys.update(
        {
            f"{prefix}{str(y)[-2:]}.zip": y
            for prefix in ("contracts", "subawards")
            for y in (2022, 2023, 2024, 2026)
        }
    )
    return fiscal_archive(db, raw / name, cache, record, keys[name], name.startswith("subawards"))


def fiscal_archive(db, path, cache, record, year, sub):
    verify(path, record)
    if sub:
        fields, agency, action = (
            SUB,
            "prime_award_awarding_agency_code",
            "subaward_action_date",
        )
    else:
        fields, agency, action = PRIME, "awarding_agency_code", "action_date"
    where = (
        f"{agency}='097' AND {action}::DATE >= DATE '{year - 1}-10-01' "
        f"AND {action}::DATE < DATE '{year}-10-01'"
    )
    recipe = (
        record["sha256"],
        fields,
        where,
        duckdb.__version__,
        ("projection", 1),
        file_digest(HERE.parent / "production-graph/treasury_inputs.py"),
    )
    key = hashlib.sha256(repr(recipe).encode()).hexdigest()
    cache.mkdir(exist_ok=True, parents=True)
    target = cache / f"{path.stem}-{key}.parquet"
    receipt = target.with_suffix(".sha256")
    expected = record["rows"]
    if target.is_file():
        if file_digest(target) != receipt.read_text().strip():
            raise ValueError("Private projection changed")
    else:
        with TemporaryDirectory(dir=cache) as td:
            draft = Path(td) / "rows.parquet"
            ingest(db, path, "loaded", fields, expected, where, scratch=td)
            db.execute("COPY loaded TO ? (FORMAT parquet, COMPRESSION zstd)", [str(draft)])
            db.execute("DROP TABLE loaded")
            digest = file_digest(draft)
            draft.rename(target)
            receipt.write_text(digest + "\n")
    if db.read_parquet(str(target)).count("*").fetchall()[0][0] != expected or not expected:
        raise ValueError("Projection row count mismatch")
    return target


def crosswalk(db, raw):
    from data.collections.build import materialize
    from data.collections.catalog import GROUPS

    for key, name in (("enduses", "workbook"), ("minerals", "minerals")):
        path = raw / (key + ".zip")
        verify(path, sources()[path.name])
        with ZipFile(path) as z, TemporaryDirectory() as tmp:
            materialize(db, name, z, GROUPS[key + "-v1"][name], tmp)
