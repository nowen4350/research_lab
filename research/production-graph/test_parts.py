import json
from itertools import product

import pytest
from parts_model import (
    BOARD,
    DRIVER,
    GRADES,
    KIT,
    MCU,
    SWITCH,
    capacity,
    contents,
    examples,
    requirements,
)
from parts_sources import integer, paper_actuators, parse_board
from product_graph import Edge, records
from study_replay import HERE, sections, verify


def test_shared_child_counts_every_path_once():
    graph = [
        Edge("unit", "configured_with", "left", "x", 2),
        Edge("unit", "configured_with", "right", "x", 3),
        Edge("left", "specifies", "board", "x", 5),
        Edge("right", "specifies", "board", "x", 7),
        Edge("board", "specifies", "chip", "x", 3),
        Edge("board", "one_of", "unconfirmed", "x"),
    ]
    assert requirements(graph, "unit") == {"left": 2, "right": 3, "board": 31, "chip": 93}
    with pytest.raises(ValueError, match="Cycle"):
        requirements([*graph, Edge("chip", "specifies", "unit", "x", 1)], "unit")
    with pytest.raises(ValueError, match="Duplicate"):
        requirements([*graph, graph[0]], "unit")
    with pytest.raises(ValueError):
        requirements([Edge("unit", "catalogued_by", "seller", "x", 1)], "unit")
    with pytest.raises(ValueError):
        requirements(graph, "unconfirmed")


def test_budget_and_lean_example():
    data = examples()
    limits = data["illustrative_component_limits"]
    assert limits["budget"] == {MCU: 2200, DRIVER: 6600, SWITCH: 13000}
    assert limits["possible"]["units"] == 98
    assert limits["possible"]["for_one_more"] == {MCU: 0, DRIVER: 0, SWITCH: 68}
    assert limits["extra_switches"]["units"] == 100
    assert limits["no_drivers"]["units"] == 0
    q = data["requirements"]
    assert [q[k] for k in (MCU, DRIVER, SWITCH)] == [22, 66, 132]
    assert q[BOARD] == 22
    assert "part:IM10A" not in q and "chip:STM32F103CBT6" not in q


def test_budgets_by_direct_enumeration():
    for x, y, a, b in product(range(1, 6), range(1, 6), range(13), range(13)):
        stock = {"x": a, "y": b}
        q = {"x": x, "y": y}
        out = capacity(q, stock)
        n = out["units"]
        assert n == max(i for i in range(14) if i * x <= a and i * y <= b)
        extra = out["for_one_more"]
        assert capacity(q, {i: stock[i] + extra[i] for i in q})["units"] == n + 1
    for invalid in ({}, {"x": -1}, {"x": 1.5}, {"missing": 4}):
        with pytest.raises(ValueError):
            capacity({"x": 2}, invalid)


def test_workbook_and_graph_counts():
    real = json.loads((HERE / "parts-results.json").read_bytes())
    edges, _ = records(kit=True)
    need = requirements(edges, KIT)
    assert len(real["boards"]) == 3
    for parts in real["boards"].values():
        for name, per_board in parts.items():
            assert need[name] == per_board * need[BOARD]
    assert real["verified_items"] == 21
    assert real["prices"]["usd"]["figures"]["total"] == "4350.5860"
    assert len(list(sections(None, kit=True))) == 1
    assert len(list(sections(HERE, kit=True))) == 2
    with pytest.raises(ValueError):
        verify("components", {})
    with pytest.raises(ValueError):
        integer(0.5)


def test_part_reference_repeats_and_daughterboard():
    pages = {
        0: "MB",
        1: "MB U1 TCAN330DCNT",
        2: "MB U100 STM32G431",
        3: "MB U2 STM32G431",
        4: "MB Q4 STL180N6F7 U5 L6387ED",
    }
    assert parse_board(pages, "MB")[MCU] == 1
    with pytest.raises(ValueError, match="revision"):
        parse_board(pages, "OTHER")
    pages[4] += " Q4 STL180N6F7"
    with pytest.raises(ValueError, match="duplicated"):
        parse_board(pages, "MB")


def test_paper_assembly_counts_require_both_tables():
    a = "B-G431B-ESC1 Motor Driver AS5600 Position Encoder"
    b = "| 6512 Actuators (2x) |\n| 5010 Actuators (3x) |"
    text = (
        f"M6C12 BLDC Drone Motor {a} TABLE I: Bill-Of-Materials\n"
        f"{a} TABLE II: Bill-Of-Materials\n{b} TABLE III: Bill-Of-Materials"
    )
    assert paper_actuators(text) == {"actuator:M6C12": 2, "actuator:5010": 3}
    for changed in (
        text.replace("TABLE III:", ""),
        text.replace("5010", "6512"),
        text.replace("AS5600", "", 1),
    ):
        with pytest.raises(ValueError):
            paper_actuators(changed)


def test_finished_mass_is_distinct_from_element_mass():
    for g in GRADES:
        assert sum(contents(100000, g).values()) == 30
    assert contents(100000, "SH") == {"nd_pr_t": 25.8, "dy_t": 4.2}
    base = examples()
    assert base["max_builds_2035"]["10_percent"]["2.5"] == 2280000
    result = base["hypothetical_full_size_fleets_2035"]
    assert result["linear_100m"]["builds"] == 14285714
    assert result["backloaded_100m"]["finished_t"] < result["linear_100m"]["finished_t"]
