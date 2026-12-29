"""Adverse alternatives to a one-for-one match between two supplier requests."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_buffer import reserves
from steel_balance_crown import AMOUNT, CN, DE, TR, break_even, capable, identical


def test_strict_pairing_keeps_use_and_lead_time():
    left = {
        "ERId": "a",
        "Created": "1",
        "PublishDate": "2",
        "RequestingImporter_OrgLegalName": "first",
        AMOUNT: "12",
        "Days": "1",
        "use": "6",
    }
    right = {
        **left,
        "ERId": "b",
        "Created": "2",
        "PublishDate": "3",
        "RequestingImporter_OrgLegalName": "other",
    }
    spec = {"Width": ("11", "13"), "Thickness": ("0.2", "0.3")}
    dims = {"a": spec, "b": dict(spec)}
    assert identical(left, right, dims)
    for k in (AMOUNT, "Days", "use"):
        assert not identical(left, {**right, k: "100"}, dims)
    assert not identical(left, right, {"a": spec, "b": {**spec, "Width": ("11", "12")}})
    assert capable(spec, ("0.2", "0.3"), 11, 13)
    assert not capable(spec, ("0.2", "0.3"), 11, 12)
    assert not capable(spec, ("0.20", "0.29"), 10, 20)
    with pytest.raises(ValueError):
        capable(spec, ("0.3", "0.2"), 10, 20)


def test_minimum_constant_share_preserves_prefixes():
    count = 0
    for pattern in product(range(4), repeat=4):
        deliveries = list(pattern) * 3
        need = [F(7, 12)] * 12
        p = break_even(deliveries, 7)
        for field in ("from_zero_carry_allowed", "no_carry"):
            threshold = p[field]
            if threshold is None:
                assert (
                    deliveries[0] == 0
                    if field == "from_zero_carry_allowed"
                    else min(deliveries) == 0
                )
            else:
                index = int(field == "no_carry")
                for ppm in [threshold - 1, threshold]:
                    volume = [F(v * ppm, 1_000_000) for v in deliveries]
                    assert (reserves(volume, need)[index] == 0) == (ppm == threshold)
            count += 1
    assert count == 512


def test_total_passes_but_early_deliveries_fail():
    assert break_even([0] + [12] * 11, 120) == {
        "full_year": 909091,
        "from_zero_carry_allowed": None,
        "no_carry": None,
    }
    assert break_even([12] * 11 + [0], 120)["from_zero_carry_allowed"] == 909091
    with pytest.raises(ValueError):
        break_even([1] * 11, 12)


def test_crown_scales_and_actual_flows():
    r = json.loads(PUBLIC.read_bytes())["fire_kg"]["crown"]
    assert r["pairs"] == 2
    assert r["fits_both_dimensions_coil_then_sheet"] == {TR: [2, 0], DE: [2, 0]}
    scale = r["annual_scale"]
    assert scale == 105_000_000 and r["reported_average_scale"] == 90_000_000
    panel = r["consumption_entries"]
    assert panel["us"][TR]["annual"] == 66920066
    assert panel["us"][DE]["rolling_request"]["zero_opening_enough"] == 17
    assert panel["us"][TR]["rolling_request"]["annual_range"][1] < r["reported_average_scale"]
    assert panel["us"][CN]["annual"] < scale
    assert panel["four"][DE]["requested_ppm"] == {
        "full_year": 406020,
        "from_zero_carry_allowed": 554151,
        "no_carry": 1153428,
    }
    assert panel["four"][DE]["with_requested_use"]["required_capacity"] == 1163914
    assert panel["plus_chicago"][DE]["with_requested_use"]["required_capacity"] == 0
    assert r["china_survey"]["if_under_39_at_least_as_large_as_45_plus_below"] == 99033931
    assert r["food_can_volume_pct"] == {"q2": 7, "h1": 11, "nine_months": 7, "annual": 5}
