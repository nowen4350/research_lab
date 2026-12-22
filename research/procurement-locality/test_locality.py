import csv
import importlib.util
import json
import random
from pathlib import Path
from zipfile import ZipFile

import pytest

HERE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("procurement_locality", HERE / "locality.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def test_shuffle_preserves_each_group():
    groups = [range(0, 50), range(50, 100)]
    result = study.shuffled(groups, list(range(100)), random.Random(1))
    assert result != list(range(100))
    assert sorted(result[:50]) == list(range(50))
    assert sorted(result[50:]) == list(range(50, 100))


def test_distance():
    assert study.kilometers((0, 0), (0, 90)) == pytest.approx(10007.54, abs=0.01)


def test_saved_demo_and_controls():
    result = study.demo()
    assert result == json.loads((HERE / "synthetic.json").read_text())
    null, planted = result["no_added_locality"], result["added_locality"]
    for measure in ("same_state", "median_km"):
        assert null["within_group"][measure]["p"] > 0.05
        assert null["pooled"][measure]["p"] == 0.005
        assert planted["within_group"][measure]["p"] == 0.005
    assert null["within_group"]["missing_state"] == 12
    assert null["within_group"]["missing_zip"] == 24


def test_archive_reader(tmp_path):
    names = [
        "contract_award_unique_key",
        "contract_transaction_unique_key",
        "action_date",
        "federal_action_obligation",
        "funding_agency_code",
        "product_or_service_code",
        "recipient_uei",
        "recipient_country_code",
        "primary_place_of_performance_country_code",
        "recipient_state_code",
        "primary_place_of_performance_state_code",
        "recipient_zip_4_code",
        "primary_place_of_performance_zip_4",
    ]
    home = ("999", "X", "U", "USA")
    rows = [
        ("a", "1", "2025-01-01", "10", *home, "USA", "S1", "S1", "012345678", "01234"),
        ("b", "3", "2025-01-01", "10", "097", *home[1:], "USA", "S1", "S1", "01234", "01234"),
        ("c", "4", "2025-01-01", "-1", *home, "USA", "S1", "S1", "01234", "01234"),
        ("d", "5", "2025-01-01", "10", *home, "CAN", "S1", "", "01234", ""),
        ("e", "6", "2025-01-01", "10", *home, "USA", "S1", "S1", "01234", ""),
    ]
    later = [("a", "2", "2025-02-01", "-4", *home, "USA", "S1", "S2", "012345678", "01235")]
    with ZipFile(tmp_path / "contracts.zip", "w") as archive:
        for number, part in enumerate((rows, later)):
            with (tmp_path / "part.csv").open("w", newline="") as stream:
                csv.writer(stream).writerows([names, *part])
            archive.write(tmp_path / "part.csv", f"part-{number}.csv")
    awards, counts = study.collapse(study.read_archive(str(tmp_path / "contracts.zip")))
    assert awards == [
        ("999:X", "U", "S1", "S2", "01234", "01235"),
        ("999:X", "U", "S1", "S1", "01234", None),
    ]
    assert counts == {"actions": 5, "awards": 4, "nonpositive": 1, "not_domestic": 1}
