"""Offline arithmetic for the US and Chinese compensation comparisons."""

import copy
import json
from itertools import product

import pytest
from desk_prices import REPORT, compare, crossing, exposure

DATA = json.loads(REPORT.read_text())


def test_baskets_and_foreign_bills():
    compare(DATA)
    broken = copy.deepcopy(DATA)
    broken["2024"]["border"]["wide"]["US"]["exports"] += 1
    with pytest.raises(ValueError, match="Net payments"):
        compare(broken)


def test_counterfactual_boundary():
    for year in DATA.values():
        for basket in year["US"]:
            us, cn = year["US"][basket], year["CN"][basket]
            for by_factory in (False, True):
                rate = crossing(us, cn, factory_only=by_factory)
                if rate is None or not 0 <= rate <= 1:
                    continue
                args = {"factory": rate} if by_factory else {"rest": rate}
                assert exposure(us, 1, **args) == pytest.approx(exposure(cn, 1, **args))


def test_task_partition():
    for year, name, share in product(DATA.values(), ("US", "CN"), (0, 0.25, 1)):
        row = year[name]["orders"]
        assert exposure(row, share, share) == pytest.approx(0.999 * row["all"] * share)
        assert exposure(row, share, factory=share) == pytest.approx(
            0.999 * share * (row["wide"] + row["factory"])
        )
    with pytest.raises(ValueError):
        exposure(row, 0.5, -0.1)


def test_electronics_changes_with_the_definition():
    for annual in DATA.values():
        us, cn = [annual[k]["C26"] for k in ("US", "CN")]
        assert us["office"] > cn["office"]
        assert us["wide"] < cn["wide"]
        assert exposure(us, 0.5, 0.1) > exposure(cn, 0.5, 0.1)


def test_use_and_production_are_different():
    cases = []
    for annual in DATA.values():
        for basket in ("orders", "common", "manufactures"):
            us, cn = [annual[k][basket] for k in ("US", "CN")]
            if exposure(us, 0.5, 0.1) < exposure(cn, 0.5, 0.1):
                cases.append(basket)
    assert cases == ["manufactures", "manufactures"]


def test_two_country_signs():
    for annual in DATA.values():
        flow = annual["border"]
        for country in ("US", "CN"):
            assert flow["tech"][country]["net"] > 0
            assert flow["wide"][country]["net"] < 0
        assert flow["office"]["CN"]["net"] > 0 > flow["office"]["US"]["net"]
