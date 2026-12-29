"""Public arithmetic, exact small economies and the limits of fungibility."""

import json
from fractions import Fraction
from itertools import product
from pathlib import Path

import pytest

REPORT = Path(__file__).with_name("civil-reserve.json")


def test_permission_to_reallocate_is_a_separate_hypothesis():
    r = json.loads(REPORT.read_text())
    assert len(r["2024"]) == 28
    for year in ("2022", "2023", "2024"):
        for row in r[year].values():
            if row["joint"] is not None:
                assert 0 <= row["joint"] <= row["us_ceiling"] + 1
    z = r["2024"]
    assert z["quarter"]["joint"] < 500000 < z["next"]["joint"]
    assert z["pooled_quarter"]["joint"] > 900000
    assert z["quarter_residual"]["us_ceiling"] is None
    assert z["pooled_residual"]["joint"] > 500000
    for k in ("at_26", "at_half", "at_full", "pooled"):
        assert 0 < z["rest_" + k]["joint"] <= z["total_" + k]["joint"] <= 1000000
    assert z["protected"]["joint"] <= z["half_gear"]["joint"] <= z["services_only"]["joint"]
    assert z["higher_partner"]["joint"] is None and z["partners_only"]["joint"] is None
    assert r["2022"]["next"]["joint"] < 500000 < r["2023"]["quarter"]["joint"]


def test_exact_price_inequality_and_care_bound():
    r = json.loads(REPORT.read_text())
    assert min(r["cut"]["weights"]) >= 0 and len(r["cut"]["weights"]) == 64
    s, g, a, b = r["cut"]["sums"]
    threshold = Fraction(9 * s + 14 * g - 10 * b, 10 * a)
    assert Fraction(250378, 10**6) < threshold < Fraction(250379, 10**6)
    h = r["care"]
    usable = h["textile"] - h["from_china"]
    internal = h["output"] - h["own"]
    need = Fraction(9, 10) * h["consumption"] - h["imports"]
    k = need * h["textile"] / (usable * internal)
    assert round((k - 1) * 10**6) == h["min_extra_ppm"]
    ceiling = (internal * Fraction(11 * usable, 10 * h["textile"]) + h["imports"]) / h[
        "consumption"
    ]
    assert round(ceiling * 10**6) == h["coverage_cap_ppm"] < 710000


@pytest.fixture
def solver():
    pytest.importorskip("scipy.optimize")
    import civil_reserve

    return civil_reserve


def example(c):
    import numpy as np
    from figaro import Network

    # No intermediate requirements. US uses one domestic and one foreign
    # equipment unit per class. Partners have one home unit and one export.
    sectors = c.CORE + c.GEAR
    n = len(sectors)
    final = np.zeros((3, n, 3, 4))
    final[0, len(c.CORE) :, 0, 3] = 1
    final[1, len(c.CORE) :, 0, 3] = 1
    final[1, len(c.CORE) :, 1, 3] = 1
    final[2, len(c.CORE) :, 1, 3] = 1
    return Network(
        ["US", "CA", "CN"],
        sectors,
        np.zeros((3, n, 3, n)),
        final,
        np.zeros((3, n, 3)),
        np.zeros((6, 3, n)),
    )


def test_partner_competition_against_closed_form(solver):
    c = solver
    n = example(c)
    for a, b, t in product([0, 0.25, 0.5, 1], [0, 0.5, 0.8, 1], [0, 0.5, 0.9]):
        for mode in ("direct", "world"):
            p = c.Policy(mode=mode, capital=t, partner=b, access=a)
            available = min(a, 2 - 2 * b) if mode == "world" else a
            best = (1 + available) / 2 - t
            result = c.world(n, p)
            if best < -1e-8:
                assert result is None
            else:
                assert result == pytest.approx(best, abs=1e-8)
            if result is not None:
                assert result <= c.local(n, p)[0] + 1e-8


def test_cut_every_chinese_export_and_keep_domestic_trade(solver):
    c = solver
    n = example(c)
    direct = c.Policy(mode="direct", capital=0, partner=1)
    world = c.replace(direct, mode="world")
    assert c.world(n, direct) == 1
    assert c.world(n, world) == 0.5
    assert not c.routes(n, world)[0][2].any()
    assert n.output[0].sum() == 5
    assert c.world(n, c.replace(world, capital=0.51)) is None


def test_no_free_goods_from_a_supplier_without_an_input(solver):
    c = solver
    n = example(c)
    # Put a Chinese intermediate into the partner's equipment production.
    # The only foreign source disappears in the worldwide run.
    n.z[2, 0, 1, len(c.CORE) :] = 1
    n.__post_init__()
    p = c.Policy(capital=0, partner=0, mode="direct")
    assert c.world(n, p) == 1
    assert c.world(n, c.replace(p, mode="world")) == 0.5
    assert c.local(n, c.replace(p, mode="world"))[0] == 1


def test_targeted_allocation_preserves_origin_caps(solver):
    c = solver
    n = example(c)
    # Only four classes have a foreign source. The fifth is purely domestic.
    n.final[1, -1, 0, 3] = 0
    n.final[0, -1, 0, 3] = 1.2
    n.__post_init__()
    p = c.Policy(capital=0, partner=0, access=0.4, pooled=True)
    assert c.world(n, p) == pytest.approx(0.7)
    assert c.world(n, c.replace(p, access=1)) == 1
    for kw in ({"access": -1}, {"partner": 1.2}, {"mode": "unknown"}, {"weighted": True}):
        with pytest.raises(ValueError):
            c.Policy(**kw)


def test_daily_buffer_and_equipment_units():
    from civil_magnets import LINE, buffer, physical

    rows = physical()
    assert len(rows) == 3
    now = rows["202610"]
    assert now["half"]["whole_lines"] == 4
    assert now["unverified"]["whole_lines"] == 6
    assert now["full"]["whole_lines"] == 10
    for n, delay, k in product(range(6), [0, 1, 29, 30, 60, 179, 180, 181], range(8)):
        q = LINE * Fraction(k, 2)
        balance = Fraction(0)
        worst = 0
        for day in range(180):
            if day >= delay:
                balance += LINE * n
            balance -= q
            worst = max(worst, -balance)
        assert worst == buffer(q, n, delay)
    with pytest.raises(ValueError):
        buffer(1, 4, -1)
