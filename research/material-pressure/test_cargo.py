"""Independently allocate small flows. Challenge evidence role and chronology."""

from itertools import accumulate, product

import cargo
import pytest

from data.evidence import read


def test_enumerate_all_taken_in_three_months():
    for need, available in product(product(range(3), repeat=3), repeat=2):
        for lag, stock in product(range(4), range(2)):

            def possible(taken, stock=stock, lag=lag, available=available):
                balance = stock
                for i, v in enumerate(taken):
                    if i >= lag:
                        balance += available[i - lag]
                    balance -= v
                    if balance < 0:
                        return False
                return True

            outcomes = {
                sum(need) - sum(t) for t in product(*(range(u + 1) for u in need)) if possible(t)
            }
            result = cargo.bound(need, available, lag, stock)[0]
            assert outcomes == set(range(result, sum(need) + 1))


def test_instructions_and_rights_do_not_transfer_ownership():
    assert "BMS" not in cargo.sponsored(control=())
    assert "BMS" in cargo.sponsored()
    assert not cargo.sponsored(equity=(("owner", "x", 5000, "some filing"),), control=())
    assert cargo.sponsored(equity=(), control=()) == set()
    assert cargo.screen({"BMS": 1, "unknown": 3}) == 0
    assert cargo.screen({"Brother Mining": 3, "Chengtun Mining": 5}) == 3
    assert (
        cargo.screen({"Brother Mining": 3, "Chengtun Mining": 5}, direct=True, majority=True) == 5
    )


def test_bills_and_gross():
    row = dict(
        bill="abc",
        date="2026-12-09",
        listed_country="Angola",
        material_origin="DRC",
        hs="740311",
        gross_mt="2.350",
        gross_kg="2350",
        bundles="2",
        brand="fixture",
    )
    assert cargo.landing([row])["gross_by_brand"] == {"fixture": 2350}
    for wrong in (
        [],
        [row, row],
        [row | {"gross_kg": "2351"}],
        [row | {"material_origin": "Angola"}],
    ):
        with pytest.raises(ValueError):
            cargo.landing(wrong)
    with pytest.raises(ValueError):
        cargo.kg("0.0001")


def test_assignment_endpoints_and_calendar_sensitivity():
    report = read(cargo.TARGET)
    assert cargo.result(report["inputs"]) == report
    q, pair, short, supply = report["cumulative_pair"]
    assert max(i - j for i, j in zip(q, pair, strict=True)) == 34230099
    assert max(i - j for i, j in zip(short, supply, strict=True)) == 13741635
    assert pair[-1] > q[-1] and supply[-1] > short[-1]
    for name in ("pair plus Metalkol", "two CMOC ventures"):
        pool = report["inputs"]["export"]["pools"][name]
        assert all(a <= b for a, b in zip(q, accumulate(pool), strict=True))
    cases = report["gaps"]["cases"]
    for full, year in zip(cases["continuous"], cases["Glencore pair"], strict=True):
        assert full[:2] == year[:2]
    assert cases["continuous"][2][2] == 0 < cases["Glencore pair"][2][2]
    assert cases["pair plus Metalkol"][1][0] == 2614850


def test_role_and_classification_switches():
    out = read(cargo.TARGET)
    weight = out["inputs"]["export"]["national"]
    tags = out["screen_kg"]
    assert (
        2 * tags["plus two smaller affiliates"] < weight < 2 * tags["allow Kaipeng country label"]
    )
    assert 2 * (tags["allow Kaipeng country label"] - out["inputs"]["export"]["bms"]) < weight
    assert out["inputs"]["trade"]["cd_us"] is None
    assert out["inputs"]["trade"]["monthly_residual"] == [11]
