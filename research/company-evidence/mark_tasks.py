"""Check the Army's two separate purchases against saved USAspending award responses."""

import argparse
from decimal import Decimal
from pathlib import Path

from mark_records import decoded, require


def verify(root):
    maintenance = decoded(root / "web/dematic.json")
    migration = decoded(root / "checks/mattox.json")
    for record, piid, request, seller, task, offers, code in (
        (maintenance, "W912NW24P0017", "W912NW23R0008", "DEMATIC CORP", "MAINTENANCE", "1", "C"),
        (
            migration,
            "W912NW25P0007",
            "W912NW24Q0082",
            "MATTOX INCORPORATED",
            "DATA MIGRATION",
            "3",
            "F",
        ),
    ):
        info = record["latest_transaction_contract_data"]
        require(
            record["generated_unique_award_id"] == f"CONT_AWD_{piid}_9700_-NONE-_-NONE-"
            and info["solicitation_identifier"] == request
            and record["awarding_agency"]["office_agency_name"] == "W6QK CCAD CONTR OFF"
            and record["place_of_performance"]["city_name"] == "CORPUS CHRISTI"
            and record["recipient"]["recipient_name"] == seller
            and record["description"] == f"ASRS {task}"
            and info["number_of_offers_received"] == offers
            and info["extent_competed"] == code,
            f"Recheck purchase, buyer and competition for {piid}",
        )
    term = maintenance["period_of_performance"]
    require(
        migration["date_signed"] == "2024-11-01"
        and migration["total_obligation"] == Decimal("13500.00")
        and term["start_date"] <= migration["date_signed"] <= term["end_date"] == "2027-01-11",
        "Recheck amount and overlapping terms",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    verify(parser.parse_args().root)
    print("Verified two awards at one office. Maintenance had one offer and migration had three.")
