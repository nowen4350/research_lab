import copy
import hashlib
import json
import math
from itertools import product

import magnet_hours as study
import pytest


@pytest.fixture
def record():
    return json.loads(study.RECORD.read_text())


def synthetic(low=100, high=120, hours=(500, 1000), **changes):
    """An invented robot that meets every requirement."""
    robot = {
        "name": "Invented",
        "chemistry": "NdFeB",
        "motors_kg": {"value": 1, "basis": "measured"},
        "magnet": {"low": low, "high": high, "basis": "measured", "scope": "whole robot"},
        "hours": {
            "low": hours[0],
            "high": hours[1],
            "basis": "observed",
            "event": "product life",
        },
    }
    return robot | changes


def test_no_reviewed_design_supports_a_ratio(record):
    out = study.summary(record)
    assert out["designs"] == 6 and out["supported"] == []
    assert out["gaps"]["ABB IRB 120"] == ["magnet mass", "hours to end of service"]
    assert out["gaps"]["EU robot vacuum base case"] == [
        "chemistry",
        "magnet mass",
        "hours to end of service",
    ]
    assert out["gaps"]["Frameless joint motor"] == [
        "whole-robot scope",
        "weighed mass",
        "service hours",
    ]
    for design in record["designs"]:
        assert design["source"] in record["sources"]
        with pytest.raises(ValueError, match="lacks"):
            study.ratio(design)
    with pytest.raises(ValueError, match="No designs"):
        study.summary({"designs": []})


def test_synthetic_bounds_contain_every_combination():
    assert study.ratio(synthetic()) == (100, 240)
    cases = 0
    for g, dg, h, dh in product((0, 1, 50), (0, 25), (10, 600), (0, 300)):
        low, high = study.intensity((g, g + dg), (h, h + dh))
        for mass, hours in product((g, g + dg / 2, g + dg), (h, h + dh / 2, h + dh)):
            assert low - 1e-9 <= 1000 * mass / hours <= high + 1e-9
            cases += 1
    assert cases == 216
    for bad in [((2, 1), (1, 1)), ((-1, 1), (1, 1)), ((1, 1), (0, 1)), ((1, 1), (2, 1))]:
        with pytest.raises(ValueError):
            study.intensity(*bad)


def test_equal_motor_mass_does_not_identify_magnets():
    light, heavy = synthetic(10, 10), synthetic(200, 200)
    assert light["motors_kg"] == heavy["motors_kg"] and light["hours"] == heavy["hours"]
    assert study.ratio(heavy)[0] == 20 * study.ratio(light)[0]
    ferrite = synthetic(chemistry="ferrite")
    assert study.ratio(ferrite) == study.ratio(synthetic())
    with pytest.raises(ValueError, match="magnet mass"):
        study.ratio(synthetic(magnet=None))


@pytest.mark.parametrize(
    ("field", "key", "value", "reason"),
    [
        ("magnet", "scope", "one motor", "whole-robot scope"),
        ("magnet", "basis", "geometry", "weighed mass"),
        ("hours", "event", "possible overhaul", "hours to end of service"),
        ("hours", "event", "observed use", "hours to end of service"),
        ("hours", "basis", "assumed", "hours to end of service"),
    ],
)
def test_partial_evidence_is_refused(field, key, value, reason):
    robot = copy.deepcopy(synthetic())
    robot[field][key] = value
    assert study.gaps(robot) == [reason]


def test_rotor_and_vacuum_arithmetic(record):
    # A 10 mm ring wall from radius 10 to 20, 10 mm long: 3 pi cm3.
    assert study.arc_mass(42, 1, 10, 10, 1, 1) == pytest.approx(3 * math.pi)
    assert study.arc_mass(42, 1, 10, 10, 0.5, 2) == pytest.approx(3 * math.pi)
    with pytest.raises(ValueError):
        study.arc_mass(10, 1, 5, 10, 1, 1)
    out = study.summary(record)
    assert out["joint_motor_g"] == [59.7, 60.5, 61.3]
    magnet = record["designs"][-1]["magnet"]
    assert [magnet["low"], magnet["high"]] == [out["joint_motor_g"][0], out["joint_motor_g"][-1]]
    assert out["vacuum_mg_per_hour_per_gram"] == {
        "3": [3.21, 3.33],
        "6": [1.6, 1.67],
        "9": [1.07, 1.11],
    }
    hours = record["designs"][0]["hours"]
    assert (hours["low"], hours["high"]) == study.vacuum_hours()[6]


def test_source_check_catches_changes(tmp_path, monkeypatch):
    class Page:
        def extract_text(self):
            return "motor  mass\n2 kg"

    monkeypatch.setattr(study, "PdfReader", lambda _: type("Pdf", (), {"pages": [Page()]}))
    (tmp_path / "a.pdf").write_bytes(b"x")
    source = {
        "sha256": hashlib.sha256(b"x").hexdigest(),
        "quotes": {"1": ["motor mass 2 kg"]},
        "terms": {"magnet": 0},
    }
    record = {"sources": {"a": source}}
    assert study.check_sources(record, tmp_path) == {"files": 1, "quotes": 1, "term_counts": 1}
    for change in ({"sha256": "0"}, {"quotes": {"1": ["magnet"]}}, {"terms": {"motor": 0}}):
        with pytest.raises(ValueError):
            study.check_sources({"sources": {"a": source | change}}, tmp_path)
    with pytest.raises(ValueError, match="Nothing"):
        study.check_sources({"sources": {}}, tmp_path)
