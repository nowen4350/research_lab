from fractions import Fraction as F
from itertools import product

import duckdb
import pytest
from workpaths import START, compare, describe, graph, route, sectors


def test_time_and_power_cutoff():
    for h0, h1, q, w in product(range(1, 9), range(1, 9), range(1, 6), [0, 40, 80]):
        row = compare(F(h0), F(h1), F(q), w)
        tie = row["break_even_extra_wh_per_new_change"]
        assert q * (w * h1 + tie) == h0 * w
        assert q * (w * h1 + tie + 1) > h0 * w
        assert row["volume_for_equal_hours"] * h1 == h0
        assert (row["labor_ratio"] > 1) == (q * h1 > h0)
    for args in [(1, 0, 1, 1), (1, 1, 0, 0), (1, 1, 1, -1), (float("nan"), 1, 1, 1)]:
        with pytest.raises(ValueError):
            compare(*args)


def test_route_retains_accounting_boundary():
    edges, _, _ = graph()
    for recipe in ["recipe:without assistant", "recipe:with assistant"]:
        trail = route(edges, recipe, "land:wheat acres", 8)
        assert "allocated_to_person_day_only" in [e.kind for e in trail]
        assert all(e.count is None for e in trail)
    with pytest.raises(ValueError):
        route(edges, "recipe:without assistant", "service:coding assistant", 8)
    with pytest.raises(ValueError):
        route(edges, START, "land:wheat acres", 1)
    with pytest.raises(ValueError):
        route(edges, "crop:wheat", "input:developer time", 8)


def test_two_paths_one_output_share():
    with duckdb.connect() as db:
        db.execute("""
        CREATE SCHEMA base;
        CREATE TABLE base.flows AS SELECT * FROM
        (VALUES ('i','A','purchases',6),('j','A','purchases',4),
          ('i','A','requirements',3), ('k','A','supply',40),
          ('m','A','supply',60), ('m','B','supply',NULL),
          ('m','C','supply',0), ('k','C','purchases',-1)) t(industry,input_code,series,amount)
        """)
        weights = dict(sectors(db))
    assert len(weights) == 4
    for buyer in ("industry:i", "industry:j"):
        steps = route(list(weights), buyer, "industry:k", 3)
        assert weights[steps[1]] == F(2, 5)
        row = describe(steps[1], {"bea_supply": "supply"}, weights, F(1, 4))
        assert row["share_in_hypothetical_group"] == [0.0, 1.0]
        assert row["domestic_output_value_share"] == 0.4
        assert "industry_purchase_usd_m" not in row


def test_distinct_workloads_and_unknown_routes():
    edges, _, _ = graph()
    assert not any(e.kind in ("served_this_sonnet_4_request_on", "same_building_as") for e in edges)
    route(edges, "service:Claude Code", "company:Ozinga", 7)
    with pytest.raises(ValueError):
        route(edges, "service:Claude Code", "benchmark:HumanEval on A10", 10)
    with pytest.raises(ValueError):
        route(edges, "trial:Google logging change", "service:Claude Code", 10)


def test_conservative_hours_and_workstation_scenarios():
    from workpaths import effects

    raw = dict(volume_factor=1.2, avoidable_workstation_W=0, allocated_hours_per_person_day=8)
    base = effects(raw)
    assert base["break_even_extra_wh_per_pass_at_fixed_volume"] == [0, 0]
    assert base["hours_ratio_at_volume"][0] < 1 < base["hours_ratio_at_volume"][1]
    assert max(effects(dict(raw, volume_factor=1.10))["hours_ratio_at_volume"]) < 1
    assert min(effects(dict(raw, volume_factor=1.26))["hours_ratio_at_volume"]) > 1
