"""Boundary, source coverage and double counting checks for the oil panel."""

import zipfile
from fractions import Fraction as F

import allocation_rules as rules
import pytest
import refiners
import refinery_audit


def test_minimum_and_ties():
    old = dict(REFGROUT=500, TOTDEMO=50, TOTEXPSB=25)
    second = dict(REFGROUT=475, TOTDEMO=50, TOTEXPSB=24)
    winner = [old, second]
    flat = [old, second | {"TOTDEMO": 48}]
    assert rules.hit(winner)
    assert not rules.protected(flat)
    assert not rules.hit([old | {"TOTEXPSB": 24}, second])
    assert not rules.hit([old, second | {"REFGROUT": 476}])
    assert not rules.hit([old | {"REFGROUT": 501}, second | {"REFGROUT": 476}])
    rows = {k: [winner, winner] for k in ("AA", "BB", "CC", "DD", "CN", "SA")}
    assert rules.classify(rows) == {"onset": "open", "persistence": "open"}
    rows.update(EE=[flat, flat], FF=[flat, None])
    assert rules.classify(rows) == {"onset": "pass", "persistence": "pass"}
    rows["AA"] = [flat, None]
    assert rules.classify(rows) == {"onset": "fail", "persistence": "open"}


def test_handle_missing_confidence_and_days():
    rows = {(f"2025-0{m}", k): (F(m), "1") for m in (4, 5, 6) for k in rules.KEYS}
    where = "2025-04", "TOTEXPSB"
    rows[where] = (F(35), "3")
    assert refiners.quarter(rows, 2025, (4, 5, 6), True) is None
    result = refiners.quarter(rows, 2025, (4, 5, 6))
    assert result["TOTEXPSB"] == F(35 * 30 + 5 * 31 + 6 * 30, 91)
    assert result["draw"] is None
    rows[where] = (F(-1), "1")
    assert refiners.quarter(rows, 2025, (4, 5, 6)) is None
    assert refiners.number(b"x") is refiners.number(b"-") is None
    with pytest.raises(ValueError):
        refiners.number(b"7*")


def test_duplicate_is_missing(tmp_path):
    path = tmp_path / "table.zip"
    record = b"KR,2025-04,TOTPRODS,TOTEXPSB,KBD,7,1"
    with zipfile.ZipFile(path, "w") as bag:
        bag.writestr("table.csv", b"\n".join([refiners.HEADER, record, record]))
    data = refiners.observations(path)
    assert data["KR"]["2025-04", "TOTEXPSB"] == (None, "duplicate")


def test_do_not_add_jet_twice():
    key = {"KEROSENE": 1, "JETKERO": -1}
    data = {
        ("KR", "2025-04", k, "TOTEXPSB", "KTONS"): v for k, v in zip(key, [13, 10], strict=True)
    }
    args = (data, "KR", 2025, [4], key, "TOTEXPSB", "KTONS")
    assert refinery_audit.quantity(*args) == 3
    data["KR", "2025-04", "KEROSENE", "TOTEXPSB", "KTONS"] = 2
    with pytest.raises(ValueError, match="Subset"):
        refinery_audit.quantity(*args)
