import json
from copy import deepcopy
from itertools import product

import pytest
from steelgraph import (
    LEDGER,
    RECORD,
    allocation_floor,
    calculate,
    extract,
    gain,
    project,
    rollup,
)


def test_published_graph_and_results():
    data = json.loads(RECORD.read_text())
    result = calculate(data["inputs"])
    assert result == data["results"]
    usa, chn = (result["countries"][k] for k in ("USA", "CHN"))
    assert (usa["sites"], chn["sites"]) == (75, 409)
    assert usa["site_L1_t"] > abs(usa["signed_gap_t"])
    assert 0 < usa["min_reassigned_ex_mini_t"] < usa["scaled_min_reassigned_t"]
    assert chn["stake_weighted_model_t"] < chn["matched_model_t"] < chn["issuer_t"]
    assert chn["nox_rate_ratio"] > 2
    assert len(json.loads(LEDGER.read_text())["documents"]) == 9


def test_eligible_route_and_adoption_change_the_order():
    stats = json.loads(RECORD.read_text())["inputs"]["worldsteel"]
    all_routes, electric = gain(stats), gain(stats, True)
    assert all_routes["extra_t"] == {"USA": 795000, "CHN": 10051000}
    assert all_routes["CN_over_US_for_growth_tie"] == 1
    assert all_routes["US_minus_CN_t_full_US_half_CN"] < 0
    assert electric["US_minus_CN_t_full_US_half_CN"] == 58209
    assert all_routes["full_US_half_CN_rounding_range_t"][1] < 0
    lo, hi = electric["full_US_half_CN_rounding_range_t"]
    assert 0 < lo < 58209 < hi
    assert electric["CN_over_US_for_growth_tie"] == pytest.approx(71.8 / 10.2)
    assert electric["US_over_CN_for_level_tie"] == pytest.approx(1005.1 * 10.2 / (79.5 * 71.8))
    with pytest.raises(ValueError):
        gain({"USA": stats["USA"]})


def test_floor_against_complete_allocations():
    # Only two of three groups are disclosed. Enumerate unknown allocations
    # and compare to the movement required when all three are visible.
    checked = positive = 0
    for total in (350000, 400000, 450000):
        for a, b, x, y in product(range(5), repeat=4):
            m, n = 100000 * a, 100000 * b
            u, v = 100000 * x, 100000 * y
            if m + n > 400000 or u + v > total:
                continue
            groups = [(q, max(0, r - 10000), r + 10000) for q, r in [(m, u), (n, v)]]
            floor = allocation_floor(400000, 400000, groups)
            obs = (u, v, total - u - v)
            model = (m, n, 400000 - m - n)
            exact = sum(abs(q * total / 400000 - r) for q, r in zip(model, obs, strict=True)) / 2
            assert 0 <= floor <= exact
            positive += floor > 0
            checked += 1
    assert checked == 600 and positive > 0


def test_floor_does_not_charge_the_same_tonne_twice():
    assert allocation_floor(1_000_000, 1_000_000, [(600000, 0, 0), (0, 600000, 600000)]) == 600000
    for groups in ([], [(11, 1, 0)], [(11, 0, 5)], [(0, 200000, 200000)]):
        with pytest.raises(ValueError):
            allocation_floor(100000, 10, groups)


def asset(i, owners):
    return dict(
        Id=i,
        NativeId=str(i),
        Country="USA",
        Sector="iron-and-steel",
        AssetType="EAF",
        Owners=[{"CompanyId": o, "CompanyName": "omitted"} for o in owners],
        Centroid={"Geometry": [1.0, 2.0]},
        Thumbnail="unneeded",
        EmissionsSummary=[
            dict(
                Gas="co2",
                ActivityUnits="t of steel",
                Activity=10,
                EmissionsFactorUnits="t of CO2 per t of steel",
                EmissionsQuantity=2,
                EmissionsFactor=0.2,
            )
        ],
    )


def test_owners_and_points_are_not_output_rows():
    raw = {"assets": [asset(3, []), asset(2, ["a", "b"]), asset(1, ["a"])]}
    payload = project(raw)
    assert "Thumbnail" not in payload and "CompanyName" not in payload
    rows = json.loads(payload)
    assert [r["Id"] for r in rows] == [1, 2, 3]
    table = rollup(rows, "USA", {})
    assert table["routes"]["EAF"] == [3, 3, 30, 6]
    assert table["no_owner_t"] == table["multi_owner_t"] == 10
    assert (table["points"], table["owner_edges"], table["distinct_owner_ids"]) == (1, 3, 2)
    assert table["repeated_owner_ids"] == 1


def test_refuse_duplicate_or_inconsistent_source():
    rows = json.loads(project({"assets": [asset(1, ["a"]), asset(2, [])]}))
    for bad in ([], rows[:1] * 2, rows * 500):
        with pytest.raises(ValueError):
            rollup(bad, "USA", {})
    for field, value in [
        ("Gas", "ch4"),
        ("Activity", -1),
        ("EmissionsQuantity", 3),
        ("ActivityUnits", "net tons"),
        ("EmissionsFactor", None),
    ]:
        bad = deepcopy(rows)
        bad[0]["EmissionsSummary"][0][field] = value
        with pytest.raises(ValueError):
            rollup(bad, "USA", {})
    with pytest.raises(ValueError, match="boundary"):
        rollup(rows, "CHN", {})
    with pytest.raises(ValueError, match="missing site"):
        rollup(rows, "USA", {"Other": (9, "Missing")})


def test_bad_inventory_and_hash_fail_before_parsing(tmp_path):
    folder = tmp_path / "steelgraph/v1"
    folder.mkdir(parents=True)
    specs = {"test.pdf": {"bytes": 1, "sha256": "0" * 64}}
    with pytest.raises(ValueError, match="inventory"):
        extract(tmp_path, specs)
    (folder / "test.pdf").write_bytes(b"x")
    with pytest.raises(ValueError, match="test.pdf"):
        extract(tmp_path, specs)


def test_mismatched_perimeters_fail():
    facts = json.loads(RECORD.read_text())["inputs"]
    facts["CN_capacity_output_10kt"][1] = 4400
    with pytest.raises(ValueError, match="four-base"):
        calculate(facts)


def test_corporate_total_would_include_foreign_steel():
    facts = json.loads(RECORD.read_text())["inputs"]
    metrics = calculate(facts)["countries"]["USA"]
    assert metrics["foreign_t"] == 3476332
    assert metrics["foreign_share_of_issuer_pct"] == pytest.approx(100 * 3832 / 15634, abs=0.0001)
    facts["US_Kosice_kt_net_2024_2023"][0] = 0
    with pytest.raises(ValueError, match="US perimeter"):
        calculate(facts)


def test_conflicting_component_sums_widen_the_chinese_interval():
    facts = json.loads(RECORD.read_text())["inputs"]
    metrics = calculate(facts)["countries"]["CHN"]
    lo, hi = metrics["four_base_output_interval_t"]
    assert lo <= 106.19e6 / 2.005 < 106.225e6 / 1.995 <= hi
    assert 0 < metrics["scaled_min_reassigned_t"] < metrics["min_reassigned_printed_total_t"]
    facts["CN_four_bases_ghg"]["p40"][0] += 1
    with pytest.raises(ValueError, match="GHG totals"):
        calculate(facts)
