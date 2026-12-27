import pytest
from cloudchain import (
    LEDGER,
    RECORD,
    compare,
    extract,
    installation,
    replay,
    verify,
)
from parts_model import requirements
from product_graph import Edge, records, walk

from data.evidence import read


def test_reviewed_graph():
    data = read(RECORD)
    result = replay(data, read(LEDGER))
    assert result["links"] == 26
    assert result["chips_per_ultraserver"] == 64
    assert set(result["joins"]) == {
        "class:non-crypto data center",
        "flow:delivered electricity",
        "material:concrete",
    }
    edges = [Edge(*e) for e in data["edges"]]
    assert (
        Edge("company:Anthropic", "runs_workloads_on", "case:Project Rainier", "cc_rainier")
        in edges
    )
    known, _ = records(centers=True)
    paths = walk(edges + known, "case:Project Rainier", 3)
    assert any(e.end == "flow:delivered electricity" and e.source == "dc_lbnl" for _, e in paths)
    # A traversal through a company does not create a counted bill of materials.
    with pytest.raises(ValueError, match="No counted requirements"):
        requirements(edges, "service:Claude Code")


def test_smaller_is_not_always_cheaper():
    rows = read(RECORD)["benchmark"]["rows"]
    costs = compare(rows[::-1], 0, 1000)
    assert [v["gpu_j_3b_minus_7b_per_call"] for v in costs.values()] == [446, 459, -242]
    assert costs["0-shot"]["added_gpu_kwh_7b"] == pytest.approx(575 / 3600, abs=5e-7)
    # Incremental calls rather than total deployment volume.
    assert compare(rows, 100, 1100) == costs


@pytest.mark.parametrize("index", [0, 1])
def test_cannot_promote_an_unresolved_pair_under_a_different_label(index):
    data = read(RECORD)
    gap = data["unresolved"][index]
    data["edges"].append([gap["from"], "uses", gap["to"], gap["sources"][0]])
    with pytest.raises(ValueError, match="Unresolved link"):
        installation(data)


def test_no_proxy_or_tariff_as_service_measurement():
    for field, bad in (("meter_kwh_per_request", 575 / 3_600_000), ("site_load_mw", 70)):
        data = read(RECORD)
        data["service"][field] = bad
        with pytest.raises(ValueError, match="Unmeasured service"):
            installation(data)


def test_fleet_chip_does_not_identify_a_model_route():
    data = read(RECORD)
    data["edges"].append(["model:Claude Sonnet 4", "runs_on", "chip:Trainium2", "cc_agreement"])
    with pytest.raises(ValueError, match="Invented dispatch"):
        installation(data)


def test_require_all_six_cells_once():
    rows = read(RECORD)["benchmark"]["rows"]
    for broken in ([], rows[:-1], rows[:-1] + rows[:1], rows * 2):
        with pytest.raises(ValueError, match="Six distinct"):
            compare(broken, 0, 1000)


def test_wrong_units_or_reordered_table():
    with pytest.raises(ValueError, match="units or workload order"):
        extract("Model Accuracy (%) Output Total Energy (Wh)", "Model 2-shot 0-shot")


def test_archive_rejects_tampering(tmp_path):
    ledger = read(LEDGER)
    folder = tmp_path / ledger["directory"]
    folder.mkdir(parents=True)
    name, doc = next(iter(ledger["documents"].items()))
    (folder / name).write_bytes(b"x" * doc["bytes"])
    with pytest.raises(ValueError, match="Changed input"):
        verify(tmp_path, ledger, read(RECORD))
