"""Independent comparisons for the two-return geometry study."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
from pad_loop import HERE, RESULTS, build, decision, divider, editions, rounded, stress


def saved():
    return json.loads(RESULTS.read_text())


def test_crossover_and_ties():
    checked = 0
    for a, b, c, d in product(range(1, 8), repeat=4):
        if not (b < a and c < d):
            continue
        old = {"system_ff": a, "ref_ff": c}
        new = {"system_ff": b, "ref_ff": d}
        for ratio in (F(a, d), F(a, d) * F(9, 10), F(a, d) * F(11, 10), F(1)):
            change = stress(new, ratio) - stress(old, ratio)
            assert (change < 0) == (ratio * d < a)
            assert (change > 0) == (ratio * d > a)
            checked += 1
    assert checked == 1764


def test_two_link_network():
    # Before the second return clamps the midpoint the potential there is 1/2.
    old = [F(1, 2), F(1, 2)]
    new = [F(1), F(0)]
    for u in range(101):
        x = F(u, 100)
        assert x * x + (1 - x) ** 2 >= sum(q * q for q in old)
    assert new[1] < old[1]
    assert (
        sum(b * b - a * a for a, b in zip(old, new, strict=True))
        == sum((b - a) ** 2 for a, b in zip(old, new, strict=True))
        == F(1, 2)
    )


def test_pins_and_layers():
    g = saved()["raw"]["geometry"]
    assert (g["nets"], g["vias"], g["pads"]) == (17, 95, 86)
    pins = g["pad_nets"]
    assert pins["U1.4"] == pins["C13.2"] == "-Vo"
    assert pins["C9.2"] == pins["L1.2"] == "GND"
    assert pins["C9.1"] == pins["C13.1"] == pins["U1.3"] == "VIN"
    assert pins["U1.5"] == pins["L1.1"] == "SW"
    assert pins["U1.8"] == pins["R3.1"] == pins["R4.2"] == "FB"
    assert pins["R3.2"] == pins["R2.1"] and pins["R2.2"] == "GND" and pins["R4.1"] == "-Vo"
    assert sum(r["matched"] for r in g["plots"].values()) == 189
    assert all(r["matched"] == r["points"] and r["max_mm"] < 0.01 for r in g["plots"].values())
    assert g["sw_to_system_mm2"] == g["all_sw_to_system_mm2"] == 0
    assert g["all_sw_to_system_gap_mm"] > 0.2
    assert g["all_sw_to_ref_mm2"] > g["sw_to_ref_mm2"]
    assert g["all_sw_to_extended_mm2"] < g["sw_land_union_mm2"]
    assert g["fb_to_ref_mm2"] == g["fb_pour_mm2"]
    assert 0 < g["sw_to_extended_mm2"] - g["sw_to_ref_mm2"] <= g["extension_mm2"]
    assert g["patch_gap_mm"] > 0


def test_divider_duty():
    high = json.loads((HERE / "buck-results.json").read_text())["figures"]["trace"]["median_high"]
    values = editions(high)
    assert rounded(values) == saved()["divider"]
    assert values["files"]["max_duty"] < high
    assert values["guide"]["min_duty"] < high < values["guide"]["max_duty"]
    # Worst stacked 1% reference and resistor errors still separate these targets.
    assert 1.01 * divider(53.6 * 1.01, 10.2 * 0.99, 49.9 * 1.01) < 8 * high / (1 - high)
    assert 0.99 * divider(143 * 0.99, 10.2 * 1.01, 49.9 * 0.99) > 11


def test_all_grids():
    x = saved()
    high = json.loads((HERE / "buck-results.json").read_text())["figures"]["trace"]["median_high"]
    assert build(x["raw"], high) == x
    for k, row in x["comparisons"].items():
        mesh = x["raw"]["meshes"][k]
        assert 0 < mesh["clamps"] < mesh["nodes"]
        assert row["equal_pct"] > 0 > row["tenth_pct"]
        assert 0.2 < row["tie_ratio"] < 0.3
        assert mesh["base"]["system_ff"] > 0  # zero projected pour overlap still couples


def test_fail_on_bad_geometry_or_reversed_assumptions():
    m = saved()["raw"]
    old = m["meshes"]["center"]["base"]
    with pytest.raises(ValueError):
        decision(old, old)
    m["meshes"]["center"]["change_ff"] += 1
    with pytest.raises(ValueError, match="energy"):
        build(m, 0.5)
    del m["meshes"]["center"]
    with pytest.raises(ValueError, match="mesh"):
        build(m, 0.5)
    with pytest.raises(ValueError):
        editions(1)
    with pytest.raises(ValueError):
        stress(old, 0)
