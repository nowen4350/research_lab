"""Keep partial leads from being joined into a factory confirmation."""

import copy
import json
import re

import pytest
from dd_factory import HERE, RECORDS, RESULT, analyze, check, gaps, plate_errors

DATA = json.loads(RECORDS.read_text())


def lead(name):
    return copy.deepcopy(next(x for x in DATA["leads"] if x["source"] == name))


def missing(item):
    return gaps(item, DATA["kva"], DATA["window"])


def test_published_result_and_note_match():
    result = analyze(DATA)
    assert result == json.loads(RESULT.read_text())
    assert result["status"] == "confirmed"
    assert result["minimum_units_by_year"] == {"2022": 2, "2023": 2, "2024": 0}
    assert result["unresolved_reversals"] == {"before": 10, "after": 9}
    assert result["domestic_share"] is None
    note = (HERE / "factory.md").read_text()
    for key, source in DATA["sources"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
        assert source["url"] in note, key


def test_only_the_read_plates_pass():
    assert {x["source"] for x in DATA["leads"] if not missing(x)} == set(DATA["plates"])
    assert len(DATA["plates"]) == 4
    assert missing(lead("network-may")) == ["rating", "build date", "finished unit"]
    assert "US origin" in missing(lead("mexico-march"))


@pytest.mark.parametrize(
    ("change", "gap"),
    [
        ({"kva": [650]}, "rating"),
        ({"kva": [10000, 14000]}, "rating"),
        ({"kva": []}, "rating"),
        ({"liquid": None}, "liquid"),
        ({"built": "2021-12"}, "build date"),
        ({"built": "2025-01"}, "build date"),
        ({"plant": None}, "plant"),
        ({"country": "MX"}, "US origin"),
        ({"specific_unit": False}, "finished unit"),
    ],
)
def test_each_requirement_can_fail_alone(change, gap):
    assert missing(lead("plate-087") | change) == [gap]


@pytest.mark.parametrize("kva", [651, 10000])
def test_the_tariff_boundary(kva):
    assert missing(lead("plate-087") | {"kva": [kva]}) == []


def test_plate_arithmetic_catches_a_changed_rating_date_or_weight():
    plate = copy.deepcopy(DATA["plates"]["plate-087"])
    assert plate_errors(plate) == []
    assert len(plate_errors(plate | {"kva": [2500]})) == 5
    newer = DATA["plates"]["plate-2023-011"]
    assert plate_errors(newer) == []
    # Whole-ampere currents still reject the next fan rating down.
    assert len(plate_errors(newer | {"kva": [2000, 2240, 2300]})) == 5
    plate["pounds"]["total"] += 1
    assert plate_errors(plate) == ["weight"]
    changed = copy.deepcopy(DATA)
    changed["plates"]["plate-087"]["built"] = "2023-11"
    with pytest.raises(ValueError, match="No matching plate"):
        analyze(changed)


def test_without_the_photographed_plates_the_case_reopens():
    changed = copy.deepcopy(DATA)
    changed["leads"] = [x for x in DATA["leads"] if not x["source"].startswith("plate")]
    result = analyze(changed)
    assert result["status"] == "unresolved"
    assert result["unresolved_reversals"] == {"before": 10, "after": 10}


def test_either_seller_chain_alone_keeps_the_finding():
    left = analyze(DATA)["units_left_without_lot"]
    assert left["eaton-2022"] == {"2022": 0, "2023": 2, "2024": 0}
    assert left["abb-2023"] == {"2022": 2, "2023": 0, "2024": 0}
    for name in left:
        changed = copy.deepcopy(DATA)
        changed["leads"] = [x for x in DATA["leads"] if x.get("lot") != name]
        assert analyze(changed)["status"] == "confirmed"


def test_one_serial_cannot_count_twice():
    changed = copy.deepcopy(DATA)
    changed["plates"]["plate-068"]["serial"] = changed["plates"]["plate-087"]["serial"]
    with pytest.raises(ValueError, match="counted twice"):
        analyze(changed)


def test_changed_or_missing_private_file_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        check(tmp_path, DATA)
    for name in ("plate-087.jpg", "plate-2023-011.webp"):
        (tmp_path / name).write_bytes(b"wrong")
        one = DATA | {"sources": {name.split(".")[0]: DATA["sources"][name.split(".")[0]]}}
        with pytest.raises(ValueError, match="Changed input"):
            check(tmp_path, one)
