"""Treasury Defense contract transactions and reported procurement subawards."""

import json
import shutil
import time
from pathlib import Path
from urllib.request import Request, urlopen

CONTRACTS = (
    "https://files.usaspending.gov/award_data_archive/FY2025_097_Contracts_Full_20261206.zip"
)
EXPORT = "https://api.usaspending.gov/api/v2/bulk_download/awards/"
WINDOW = {"start_date": "2024-10-01", "end_date": "2025-09-30"}
AGENCY = {"type": "awarding", "tier": "toptier", "name": "Department of Defense"}
ORDER = {
    "filters": {"agencies": [AGENCY], "date_range": WINDOW, "sub_award_types": ["procurement"]},
    "file_format": "csv",
}


def groups(source):
    return {
        "contracts-v1": {
            "contracts": source(
                CONTRACTS,
                {
                    "contracts": "awarding_agency_code = '097' AND "
                    "action_date_fiscal_year='2025' AND contract_transaction_unique_key IS NOT NULL"
                },
                reader="contracts",
                transport="stream",
                max_bytes=2_000_000_000,
            )
        },
        "subaward-sample-v1": {
            "subawards": source(
                SEARCH,
                {
                    "subawards": "subaward_date BETWEEN '2024-10-01' AND '2025-09-30' "
                    "AND prime_key IS NOT NULL"
                },
                reader="sample",
                transport="sample",
            )
        },
        "subawards-v1": {
            "subawards": source(
                EXPORT,
                {
                    "subawards": "subaward_date BETWEEN '2024-10-01' AND '2025-09-30' "
                    "AND prime_key IS NOT NULL AND prime_award_awarding_agency_code='097'"
                },
                reader="subawards",
                transport="treasury",
                max_bytes=400_000_000,
            )
        },
    }


def export_url():
    req = Request(
        EXPORT, data=json.dumps(ORDER).encode(), headers={"Content-Type": "application/json"}
    )
    with urlopen(req, timeout=90) as response:
        job = json.load(response)
    status = job["status_url"]
    if not status.startswith("https://api.usaspending.gov/api/v2/download/status"):
        raise ValueError("Unknown Treasury status URL")
    for _ in range(60):
        with urlopen(status, timeout=90) as response:
            state = json.load(response)
        if state["status"] == "finished":
            url = state["file_url"]
            if not url.startswith("https://files.usaspending.gov/generated_downloads/"):
                raise ValueError("Unknown export URL")
            return url, int(state["total_rows"])
        if state["status"] == "failed":
            raise ValueError("Treasury export failed")
        time.sleep(30)
    raise TimeoutError(f"Treasury still preparing {job['file_name']}")


CONTRACT_FIELDS = """
contract_transaction_unique_key,contract_award_unique_key,award_id_piid,
modification_number,action_date,action_date_fiscal_year,
CAST(federal_action_obligation AS DECIMAL(24,2)) AS obligation,
awarding_agency_code,awarding_sub_agency_name,funding_agency_code,
recipient_uei,recipient_name,recipient_parent_uei,cage_code,
product_or_service_code,product_or_service_code_description,naics_code,naics_description,
primary_place_of_performance_country_code,transaction_description
"""


SUBAWARD_FIELDS = """
prime_award_unique_key AS prime_key,prime_award_piid,prime_award_awarding_agency_code,
prime_awardee_uei AS prime_uei,prime_awardee_name AS prime_name,prime_award_naics_code,
subaward_sam_report_id,subaward_number AS subaward_id,
CAST(subaward_amount AS DECIMAL(24,2)) AS subaward_amount,
subaward_action_date AS subaward_date,subawardee_uei AS sub_uei,
subawardee_name AS subrecipient,subaward_description,subaward_sam_report_last_modified_date
"""


def read_files(db, key, archive, scratch):
    pattern = "contracts_full" if key == "contracts" else "subaward"
    members = [n for n in archive.namelist() if n.lower().endswith(".csv") and pattern in n.lower()]
    if not members:
        raise ValueError(f"No {key} members")
    for i, member in enumerate(members):
        path = Path(scratch) / "transactions.csv"
        with archive.open(member) as src, path.open("wb") as out:
            shutil.copyfileobj(src, out, 4 * 1024**2)
        fields = CONTRACT_FIELDS if key == "contracts" else SUBAWARD_FIELDS
        action = f"CREATE TABLE {key} AS" if not i else f"INSERT INTO {key} BY NAME"
        db.execute(
            f"""{action} SELECT {fields} FROM read_csv(?,header=true,
             all_varchar=true,delim=',',quote='"',escape='"',max_line_size=8000000)""",
            [str(path)],
        )
        path.unlink()


SEARCH = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
FIELDS = [
    "Awarding Agency",
    "Prime Award ID",
    "Prime Award Recipient UEI",
    "Prime Recipient Name",
    "Sub-Award Amount",
    "Sub-Award Date",
    "Sub-Award ID",
    "Sub-Awardee Name",
    "Sub-Recipient UEI",
    "Sub-Award Type",
    "NAICS",
    "PSC",
]


def sample():
    from .fetch import packed

    pages = {}
    for number in range(1, 11):
        payload = {
            "filters": {
                "agencies": [AGENCY],
                "time_period": [WINDOW],
                "award_type_codes": list("ABCD"),
            },
            "subawards": True,
            "fields": FIELDS,
            "page": number,
            "limit": 100,
            "sort": "Sub-Award Amount",
            "order": "desc",
        }
        req = Request(
            SEARCH, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
        )
        with urlopen(req, timeout=90) as stream:
            raw = stream.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Oversized award search page")
        pages[f"page-{number:02}.json"] = raw
        time.sleep(0.8)
    return packed(pages), {}


def load_sample(db, archive):
    import pyarrow as pa

    records = []
    for page, member in enumerate(archive.namelist(), 1):
        result = json.loads(archive.read(member))
        if len(result["results"]) != 100 or result["page_metadata"]["page"] != page:
            raise ValueError("Incomplete award search page")
        for pos, row in enumerate(result["results"], 1):
            records.append(
                dict(
                    page=page,
                    position=pos,
                    prime_key=row["prime_award_generated_internal_id"],
                    prime_uei=row["Prime Award Recipient UEI"],
                    prime_name=row["Prime Recipient Name"],
                    subaward_id=row["Sub-Award ID"],
                    subrecipient=row["Sub-Awardee Name"],
                    sub_uei=row["Sub-Recipient UEI"],
                    subaward_date=row["Sub-Award Date"],
                    amount=str(row["Sub-Award Amount"]),
                )
            )
    if len(records) != 1000:
        raise ValueError("Expected ten complete award pages")
    db.from_arrow(pa.Table.from_pylist(records)).project(
        "* EXCLUDE(amount), amount::DECIMAL(24,2) AS subaward_amount"
    ).create("subawards")
