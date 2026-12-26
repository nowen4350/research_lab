"""Read the Treasury IDV supplements. An IDV is a purchasing agreement, including inactive ones."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ledger_inputs import HERE, read, verify

FILES = read(HERE / "base-files.json")
FIELDS = [
    "contract_transaction_unique_key",
    "contract_award_unique_key",
    "action_date",
    "modification_number",
    "product_or_service_code",
    "naics_code",
    "recipient_uei",
    "number_of_offers_received",
    "awarding_office_code",
    "solicitation_identifier",
]


def appendix(db, raw):
    db.execute("""CREATE OR REPLACE TEMP TABLE base_supplement(
        action_id VARCHAR,award VARCHAR,signed_day DATE,modification VARCHAR,psc VARCHAR,
        industry VARCHAR,uei VARCHAR,offers VARCHAR,office VARCHAR,solicitation VARCHAR)""")
    summary = {}
    for name, source in FILES.items():
        path = raw / name
        verify(path, source)
        if source["columns"] != FIELDS or not 0 < source["rows"] < 500_000:
            raise ValueError("Check transaction selection and download ceiling")
        (span,) = source["filters"]["time_period"]
        with ZipFile(path) as archive, TemporaryDirectory() as folder:
            members = [
                item
                for item in archive.infolist()
                if item.filename.endswith(".csv") and item.file_size > 0
            ]
            if not members or any(not f.filename.startswith("Contracts_Prime") for f in members):
                raise ValueError("Unexpected member population")
            files = []
            for i, item in enumerate(members):
                draft = Path(folder) / f"{i}.csv"
                with archive.open(item) as stream, draft.open("xb") as out:
                    shutil.copyfileobj(stream, out, 4 << 20)
                files.append(str(draft))
            db.execute(
                """CREATE OR REPLACE TEMP TABLE selected_idvs AS
                SELECT COLUMNS(*) FROM read_csv(?,header=true,all_varchar=true,
                     delim=',',quote='"',escape='"')""",
                [files],
            )
            if db.table("selected_idvs").columns != FIELDS:
                raise ValueError("Check the Treasury agreement fields")
            count, distinct, valid, bases = db.execute(
                """SELECT count(*),count(DISTINCT contract_transaction_unique_key),
                   countif(starts_with(contract_award_unique_key, 'CONT_IDV_')
                    AND action_date::DATE BETWEEN ?::DATE AND ?::DATE),
                   countif(trim(modification_number)='0') FROM selected_idvs""",
                [span["start_date"], span["end_date"]],
            ).fetchall()[0]
            if not (count == distinct == valid == source["rows"] and 0 < bases <= count):
                raise ValueError(f"Check distinct actions in {name}")
            db.execute("""INSERT INTO base_supplement
                SELECT trim(contract_transaction_unique_key),trim(contract_award_unique_key),
                   action_date::DATE,trim(modification_number),trim(product_or_service_code),
                   trim(naics_code),trim(recipient_uei),trim(number_of_offers_received),
                   trim(awarding_office_code),trim(solicitation_identifier)
                FROM selected_idvs WHERE trim(modification_number)='0'""")
            db.execute("DROP TABLE selected_idvs")
            summary[name] = {"actions": count, "bases": bases}
    if db.execute("""SELECT count(*)=0 OR count(DISTINCT action_id)<>count(*)
                     FROM base_supplement""").fetchall()[0][0]:
        raise ValueError("Empty or overlapping supplements")
    return summary
