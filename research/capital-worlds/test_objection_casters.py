"""Test plant-to-gauge transport and the parcel clock without a scientific stack."""

from dataclasses import replace
from datetime import date, timedelta

import pytest
from objection_cadence import deadlines
from objection_casters import UNIT, annual_cut, compatible, ramp
from test_objection_supply import order


def slab(mm, width):
    a = order()
    a.form.dims = ((mm, mm), (4720, 10975), (width, width))
    a.form.dimension_note = "THICKNESS PLUS 7 MM, MINUS 7 MM. WIDTH PLUS 15 MM, MINUS 15 MM."
    return a


def test_site_routes_change_with_rounding_and_width():
    assert compatible(slab(200, 1690)).sites == ("valley",)
    assert not compatible(slab(200, 1691)).sites
    assert compatible(slab(200, 1830), width=False).sites == ("valley",)
    assert not compatible(replace(slab(200, 1365), sites=("gary",)), explicit=True).sites
    assert compatible(slab(225, 855)).sites == ("gary",)
    assert set(compatible(slab(225, 1250)).sites) == {"gary", "granite"}
    assert compatible(slab(215, 1250)).sites == ("granite",)
    assert compatible(slab(215, 1250), source="epd").sites == ()
    assert compatible(slab(215, 1250), source="epd", extra=0.25).sites == ("granite",)
    assert compatible(slab(220, 1250), source="epd", extra=1.59).sites == ("granite",)
    assert "gary" in compatible(slab(220, 1250), source="epd", extra=1.6).sites


def test_clock_and_transition_arithmetic():
    a = date(2018, 5, 5)
    due = deadlines(a, 45, 80)
    assert (
        len(set(due)) == 45
        and due[0] == a + timedelta(days=80)
        and due[-1] == a + timedelta(days=365)
    )
    assert all(6 <= (b - c).days <= 7 for b, c in zip(due[1:], due[:-1], strict=True))
    assert deadlines(a, 1, 365) == [a + timedelta(days=365)]
    for invalid in [(0, 80, 0), (45, 0, 0), (45, 365, 0), (45, 80, 80)]:
        with pytest.raises(ValueError):
            deadlines(a, *invalid)
    q = compatible(slab(220, 950))
    slots, delta = ramp([q.lots()[0]])
    assert len(slots) == len(delta)
    assert annual_cut([q])["increase_t"] == pytest.approx(sum(delta) * UNIT, abs=0.001)
    assert sum(delta) == pytest.approx((18 * 1500 + 31 * 1300) / 365)
