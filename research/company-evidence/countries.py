"""Count explicit country fields in the pinned FY2025 Defense files, without exporting names."""

import json
import shutil
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import duckdb

from data.collections.cache import verified_files

FIELDS = {
    "contracts": """contract_award_unique_key AS link_id, recipient_country_code AS recipient,
        country_of_product_or_service_origin_code AS origin,
        primary_place_of_performance_country_code AS performance""",
    "subawards": """subawardee_uei AS link_id, subawardee_country_code AS recipient,
        subaward_primary_place_of_performance_country_code AS performance""",
}


def summarize(db, table, total):
    fields = db.table(table).columns[1:]
    if db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] != total:
        raise ValueError("Row count differs from the locked release")
    for field in fields:
        print(
            table,
            field,
            db.execute(f"""SELECT count(*), count(*) FILTER (
               WHERE {field} IN ('CN','CHN')), count(*) FILTER (WHERE {field} IS NULL),
               count(DISTINCT link_id) FILTER (WHERE {field} IN ('CN','CHN')),
               count(*) FILTER (WHERE {field} IN ('CN','CHN') AND link_id IS NULL)
               FROM {table}""").fetchone(),
        )
    if table == "contracts":
        print(
            "contracts both recipient and origin",
            db.execute("""
          SELECT count(*) FROM contracts WHERE recipient IN ('CN','CHN')
          AND origin IN ('CN','CHN')""").fetchone(),
        )


def main(root):
    with tempfile.TemporaryDirectory() as tmp, duckdb.connect(config={"threads": 2}) as db:
        path = Path(tmp) / "part.csv"
        for table, fields in FIELDS.items():
            lock = json.loads(Path(f"data/collections/{table}-v1.json").read_bytes())
            with ZipFile(verified_files(root, lock)[table]) as z:
                names = [n for n in z.namelist() if n.lower().endswith(".csv")]
                for i, name in enumerate(names):
                    with z.open(name) as src, path.open("wb") as out:
                        shutil.copyfileobj(src, out, 4194304)
                    op = f"CREATE TABLE {table} AS" if i == 0 else f"INSERT INTO {table}"
                    db.execute(
                        f"""{op} SELECT {fields} FROM read_csv(?, header=true,
                        all_varchar=true,delim=',',quote='"',escape='"',max_line_size=8000000)
                        """,
                        [str(path)],
                    )
                    path.unlink()
            summarize(db, table, lock["counts"][table])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
