import json
from itertools import product

import pytest
from compile_monitor import BEGIN, END, HERE, STUDY, project, render, select_path
from monitor import allocation


@pytest.fixture
def record():
    return json.loads((HERE / "monitor.json").read_bytes())


def test_actual_projection(record):
    source = STUDY.read_text()
    assert source == render(source, record)
    assert project(record).count("def ") == 7
    assert project(record).count('("VN:') == 2
    # Changing the unrelated marking branch does not affect this projection.
    record["design"]["inputs"]["VN:main_board"] = ["unknown:chip"]
    assert source == render(source, record)


def test_no_inference_from_trade_or_the_mark(record):
    record["design"]["inputs"]["VN:display_module"].remove("CN:open_cell")
    record["candidate_inputs"]["VN:display_module"].append("CN:open_cell")
    record["design"]["marking_basis"] = "CN:open_cell"
    with pytest.raises(ValueError, match="No documented"):
        project(record)


def test_reject_unchecked_source_text(record):
    record["design"]["inputs"] = {
        "VN:monitor": ['unknown:"'],
        'unknown:"': ["CN:open_cell"],
    }
    with pytest.raises(ValueError, match="identifier"):
        project(record)


@pytest.mark.parametrize("bad", [True, 0, -1, 0.5, "500"])
def test_mass_must_be_a_positive_integer(record, bad):
    record["stress"]["minimum_grams"] = bad
    with pytest.raises(ValueError, match="positive integer"):
        project(record)


def test_refresh_is_narrow(record):
    source = STUDY.read_text()
    record["stress"]["minimum_grams"] += 1
    updated = render(source, record)
    assert updated != source
    assert updated.partition(BEGIN)[0] == source.partition(BEGIN)[0]
    assert updated.partition(END)[2] == source.partition(END)[2]
    assert render(updated, record) == updated
    with pytest.raises(ValueError, match="one generated block"):
        render(source + BEGIN, record)


def test_shortest_route_and_cycles():
    inputs = {"x": ["y", "x", "z"], "z": ["w"], "y": ["x", "z", "w"]}
    assert select_path(inputs, "x", "w") == [("x", "y"), ("y", "w")]
    with pytest.raises(ValueError):
        select_path(inputs, "x", "missing")


def test_physical_and_allocation_boundaries(record):
    pools = record["china_to_vietnam"]["2025"]
    grams = record["stress"]["minimum_grams"]
    gain = record["us_gain"]
    assert allocation(gain, **pools["852491"], grams=grams) == (0, gain)
    assert gain - allocation(gain, **pools["852411"], grams=grams)[1] == 5861329


def test_cutoff_with_flexible_stock_by_enumeration():
    # Split an order among other designs, finished stock, and assembly from
    # existing modules. No new cells. Compare the exact integer boundary.
    for order, other, stock in product(range(8), repeat=3):
        possible = any(
            a + b + c == order and b + c <= stock
            for a, b, c in product(range(other + 1), range(stock + 1), range(stock + 1))
        )
        assert possible == (order <= other + stock)
