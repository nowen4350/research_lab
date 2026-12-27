"""Offline checks. The locked script separately tests the numerical code."""

import json
from fractions import Fraction as Q

import pytest
from stop180_inputs import BRIDGE, HERE, verify
from stop180_lines import SHORT_TON, refinery_ceiling
from stop180_routes import dispatch, link, path_loss
from stop180_trade import Line, assemblies, balanced, count_test, sector, shift


def line(china=1000, world=2000, price=1, unit="NO", vn=0, name="part"):
    return Line(
        (name, unit, "336310", "30230"),
        china,
        world,
        china * price,
        china * price + world - china,
        vn,
        0,
    )


def test_territory_and_unit_checks():
    assert [sector(x) for x in ("325410", "325999", "336110", "336610", "999999")] == [
        "C21",
        "C20",
        "C29",
        "C30",
        None,
    ]
    assert all(
        sector(n) == k
        for k, (_, codes) in BRIDGE.items()
        for n in codes.split()
        if not n.startswith("-")
    )


def test_price_equivalence():
    assert balanced([line(price=2)])["conversion"] == 0.5
    assert balanced([line(unit="M")])["conversion"] is None
    assert balanced([line(price=1), line(price=1, unit="KG")])["conversion"] == 1


def test_offsets_do_not_claim_origin():
    a = {"a": line(), "b": line(), "c": line(), "d": line(china=999)}
    b = {
        "a": line(700, 1900, vn=200),
        "b": line(700, 2000, unit="KG"),
        "c": line(700, 2000, name="changed"),
        "d": line(0, 2000),
    }
    row = shift(a, b, "NO", parts=True)
    assert (row["matched"], row["exposed"], row["large_drop"]) == (2, 1, 1)
    assert row["median_offset_pct"] == 66.667
    assert row["without_vn_mx_gains_pct"] == 0
    with pytest.raises(ValueError, match="No matched"):
        shift(a, b, "KG")


def test_no_negative_or_overfull_offset():
    a = {"x": line()}
    assert shift(a, {"x": line(0, 100)}, "NO")["zero_offset"] == 1
    assert shift(a, {"x": line(0, 4000)}, "NO")["full_offset"] == 1


def test_late_units_cannot_recover_lost_slots():
    assert dispatch([0, 0, 2, 2], 1, 0) == 2
    assert dispatch([2, 2, 0, 0], 1, 0) == 0


def test_affected_month_and_prior_deficit():
    blank = {"cspv_w": 0, "china_w": 0, "kenya_w": 0}
    panel = [blank] * 9 + [{"cspv_w": 31, "china_w": 0, "kenya_w": 31}]
    assert path_loss(panel, 1, 0, 0, 1, "_w") == (153, 27)
    assert path_loss(panel, 1, 0, 0, 0, "_w") == (153, 0)
    with pytest.raises(ValueError, match="Overlapping"):
        path_loss(panel, 1, 0, 0, 2, "_w")


def test_revisions_remain_visible():
    row = {"cspv_w": 2, "china_w": 0, "kenya_w": 1, "kenya_entry_w": 1, "cspv_entry_w": 2}
    panel = {m: {"month": row, "ytd": {k: v * m for k, v in row.items()}} for m in range(1, 11)}
    panel[6]["ytd"]["kenya_w"] -= 2
    assert link(panel)["october_minus_months_w_or_no"]["kenya_w"] == 0
    assert link(panel)["max_running_revision"]["kenya_w"] == 2


def test_quantity_cannot_exceed_assemblies():
    data = {
        k: line() for k in ["8708401110", "8708401150", "8512300020", "8505110070", "8505110050"]
    }
    assert count_test(data, Q(500))["two_gearbox_codes"]["assembly_cap_pct"] == 100
    data["8512300020"] = line(unit="KG")
    with pytest.raises(ValueError, match="unit"):
        count_test(data, Q(500))


def test_physical_rate(tmp_path):
    path = tmp_path / "rates.txt"
    path.write_text("".join(f'"TOTASS" {y} ' + "1 " * 10 + "\n" for y in range(2023, 2027)))
    assert assemblies(path)[2026] == 500000
    path.write_text('"TOTASS" 2026 1 2\n')
    with pytest.raises(ValueError, match="rates"):
        assemblies(path)


def test_ceiling_and_measure():
    assert SHORT_TON < 1
    assert refinery_ceiling(100, 30) == 120
    assert refinery_ceiling(100, 0) == 100


def test_source_guards(tmp_path):
    with pytest.raises(ValueError, match="No files"):
        verify(tmp_path, "nonexistent")
    doc = json.loads((HERE / "stop180-files.json").read_text())
    any_input = next(k for k, v in doc["documents"].items() if "source" in v["checks_for"])
    path = tmp_path / any_input
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed source"):
        verify(tmp_path, "source")


def test_temporal_probes():
    score = json.loads((HERE / "stop180-validation.json").read_text())
    assert score["2025"]["material"]["test"] == "open"
    assert score["2025"]["output"]["test"] == "pass"
    for y in ("2024", "2025"):
        for panel in score[y].values():
            n = panel["n"]
            assert n == len(panel["observations"])
            for result in panel["scores"].values():
                assert result["right"] + result["ties"] + result["wrong"] == n * (n - 1) // 2
