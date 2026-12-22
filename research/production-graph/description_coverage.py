"""Exploratory checks on how much wording appears under different recipients."""

import argparse
import json
from pathlib import Path

import duckdb
from brand_read import AUGUST, HERE, file_digest, freeze, ingest, scope
from treasury_inputs import results


def coverage(db):
    rows = results(db, (HERE / "description-coverage.sql").read_text())
    return {row["sector"]: {k: v for k, v in row.items() if k != "sector"} for row in rows}


def run(root):
    if freeze() != json.loads((HERE / "brand-lock.json").read_bytes()):
        raise ValueError("Brand search has changed")
    initial = json.loads((HERE / "brand-results.json").read_bytes())
    projection = (
        HERE / "brand-fields.sql"
    ).read_text() + ", product_or_service_code_description AS psc_label"
    ram = Path("/dev/shm")
    output = {}
    for year, (n, digest) in AUGUST.items():
        archive = root / "industry/august" / f"FY{year}_097_Contracts_Full_20260806.zip"
        if file_digest(archive) != digest:
            raise ValueError("Unexpected input version")
        with duckdb.connect(
            config={"threads": 3, "memory_limit": "8GiB", "temp_directory": ""}
        ) as db:
            ingest(
                db,
                archive,
                "annual",
                projection,
                n,
                f"awarding_agency_code='097' AND action_date_fiscal_year='{year}'",
                scratch=ram if ram.is_dir() else None,
            )
            population = scope(db, year)
            expected = initial[str(year)]
            if (
                population != expected["population"]
                or population["no_action_key"]
                or population["repeated_keys_beyond_first"]
            ):
                raise ValueError("Action keys or eligible sample changed")
            groups = coverage(db)
            if (
                sum(g["actions"] for g in groups.values()) != population["eligible_actions"]
                or groups["component"]["awards"] != expected["components"]["awards"]
            ):
                raise ValueError("Transaction join changed the sample")
            output[str(year)] = groups
    return output


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    numbers = run(args.root)
    if args.show:
        print(json.dumps(numbers, indent=2, sort_keys=True))
    elif numbers != json.loads((HERE / "description-results.json").read_bytes()):
        raise ValueError("Description counts changed")
    else:
        print("Text reuse and coverage match description-results.json for both periods")
