"""Supply, scope and unit regression tests with synthetic dossiers."""

from datetime import date
from types import SimpleNamespace

import pytest
from objection_archive import SELLERS
from objection_forms import compare, compatible, same_amount
from objection_inputs import Book, Claim, Request
from objection_ledger import bridge, china, tally
from objection_supply import (
    AK,
    CSI,
    NET,
    US,
    Order,
    available,
    budgets,
    orders,
    resize,
    solve,
)


def order(doc=1, mt=1.5e6, code="7207120050", buyer=CSI):
    r = Request(
        doc,
        date(2018, 7, 1),
        code,
        buyer,
        mt * 1000,
        1,
        ("CHINA",),
        (("CHINA", mt * 1000),),
        "5/2/2018",
        "slab",
    )
    n = SimpleNamespace(
        lead=60,
        shipments=10,
        kg=r.kg,
        past=r.kg / 2,
        code=code,
        unavailable=1,
        chem=((0, 0.01),),
        dims=((20, 22),),
        slab="YES",
    )
    return Order(r, n, US, mt)


def test_order_windows_and_equal_parcels():
    x = order()
    a, b = x.lots("first")
    assert a.demand == 150000 and a.demand + b.demand == x.tonnes
    assert (a.end - a.start).days == 60 and (b.end - a.start).days == 365
    assert solve([x])["call_1"]["gap_t"] == 0
    assert solve([x], timing="56")["call_1"]["gap_t"] > 0
    with pytest.raises(ValueError):
        x.lots(shift=600)


def test_net_tons_output_and_single_site_budget():
    a, b = date(2018, 1, 1), date(2019, 1, 1)
    assert available(US, a, b, budgets("gross")) == pytest.approx(17_000_000 * NET)
    assert available(US, a, b, budgets("nominal")) == pytest.approx((17_000 - 11_893) * 1000 * NET)
    assert available(AK, a, b, budgets()) == pytest.approx(491370)
    assert available(["granite"], a, date(2018, 7, 1), budgets()) == 0
    assert available(US, a, b, budgets("adjusted")) < available(US, a, b, budgets("nominal"))


def test_coverage_and_observable_limits():
    assert compare([(0.01, 0.04)], [(0.01, 0.04)]) == "same"
    assert compare([(0.01, 0.04)], [(0, 0.04)]) == "covers"
    assert compare([(0.01, 0.04)], [(0.02, 0.05)]) == "overlap"
    assert compare([(0.01, 0.04)], [(0.05, 0.06)]) == "disjoint"
    assert compare([(0.01, 0.04)], [(None, 0.06)]) == "absent"
    assert compare([(0.01, 0.04)], [(5, 6)]) == "invalid"
    x = order()
    assert same_amount(x.req.kg, x.req.kg + 64)
    assert not same_amount(None, None)
    bad = SimpleNamespace(code=x.req.code, ref=2, kg=x.req.kg)
    assert not compatible(x.req, x.form, bad)


def test_response_unit_and_routes():
    x = order()
    b = Book(requests={1: x.req})
    b.flags[1] = ("denied", "denied_incomplete")
    b.claims[1] = [
        Claim(5, SELLERS[0], current="NO", kg=50),
        Claim(6, SELLERS[1], current="YES", kg=50),
        Claim(7, SELLERS[1], current="YES", kg=50),
        Claim(8, SELLERS[2], current="YES", kg=50),
    ]
    quantities = tally(b.pairs())
    assert quantities["copied"]["kg"] == 200 and quantities["once"]["kg"] == x.req.kg
    assert quantities["seller_request"]["kg"] == 3 * x.req.kg
    assert bridge(b, list(b.pairs()))["any_current"]["total"]["n"] == 1
    assert china([x.req])["balanced_china_kg"] == x.req.kg
    source = ({1: x.form}, {}, {})
    assert len(orders(b, source, "bulk")) == 1
    assert set(orders(b, source, "bulk")[0].sites) == set(US + AK)
    assert not orders(b, source, "production")
    assert not orders(b, source, "native")
    b.claims[1] = b.claims[1][:1]
    assert not orders(b, source, "bulk")
    assert orders(b, source, "universe")[0].sites == ()
    with pytest.raises(ValueError):
        orders(b, source, "unrecognized")


def test_aggregation_changes_the_interpretation_not_the_data():
    data = [order(), order(2), order(3, buyer="other")]
    assert len(resize(data, "exact")) == 2 and len(resize(data, "buyer_code")) == 2
    assert sum(x.tonnes for x in resize(data, "clarified")) == pytest.approx(3.8e6)
    assert sum(x.tonnes for x in resize(data, "past_cap")) == pytest.approx(2.25e6)
    assert sum(x.tonnes for x in data) == 4.5e6
