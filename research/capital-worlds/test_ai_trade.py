"""Exercise the two directional accounts independently of the printed results."""

from itertools import product

import pytest
from ai_trade import (
    INPUTS,
    Account,
    Market,
    accounts,
    crossing,
    gain,
    hours,
    saved,
    scenarios,
    verify,
)

from data.evidence import read


@pytest.fixture
def markets():
    return scenarios(read(INPUTS))


def test_coverage(markets):
    assert markets == (Market(73009, 8921, 90), Market(11772, 6, 30))
    data = read(INPUTS)
    data["imports"].pop()
    with pytest.raises(ValueError, match="every year"):
        scenarios(data)


def test_bad_raw(tmp_path):
    (tmp_path / "jetson.html").write_text("changed")
    with pytest.raises(ValueError, match="Changed input"):
        verify(read(INPUTS), tmp_path, tmp_path)


def test_optional_execution():
    assert hours(30, 90) == 0
    assert gain(0, 999) == 0
    assert saved() == pytest.approx(1 - 1071415 / 1072710)
    assert gain(2000, 500, saved(recovery=9)) == 0
    assert gain(1440, 165) == pytest.approx(34.236144)
    assert gain(1440, 165, fee=50) == 0
    assert gain(2400, 165) - gain(2400, 165, fee=50) == pytest.approx(50)


def test_crossing_by_direct_comparison(markets):
    n = 0
    for days, s, extra, stopped in product(
        (180, 1095), (0, 0.25, 0.5, 0.75, 1), (400, 500, 600), (0, 1)
    ):
        f = saved(extra)
        v = crossing(markets, days, s, f, interrupted=stopped)
        for offset in (-0.001, 0, 0.001):
            g = [gain(hours(days, m.lag), v + offset, f) for m in markets]
            u, c = accounts(markets, g, s)
            diff = u.outside - c.outside if stopped else u.exchange - c.exchange
            if offset:
                assert diff * offset > 0
            else:
                assert diff == pytest.approx(0, abs=1e-6)
            n += 1
    assert n == 180
    assert crossing(markets, 50, 0.25) is None
    assert crossing(markets, 180, 0.25, saved(recovery=9)) is None


def test_balance_and_response(markets):
    u, c = accounts(markets, [gain(t, 165) for t in (1440, 2400)], 0.25)
    assert u.exchange > c.exchange and u.outside < c.outside
    assert u.response_threshold() == pytest.approx(0.001458545)
    assert c.response_threshold() == pytest.approx(0.9870245)
    assert Account(1, 0, 0).response_threshold() is None
    assert u.response_threshold(cost=u.buyer + 1) > 1


def test_rent_and_replacement(markets):
    n = 0
    for u, c, s, x, y in product(
        range(4), range(4), (0, 0.25, 0.5, 0.75, 1), (0, 0.5, 1), (0, 0.5, 1)
    ):
        a, b = accounts(markets, (u, c), s, (u * x, c * y))
        assert a.exchange + b.exchange == 81930 * u + 11778 * c
        assert a.buyer + b.seller == 8921 * u * (1 - x)
        assert b.buyer + a.seller == 6 * c * (1 - y)
        assert (a.buyer < b.seller) == (0 < u * (1 - x) < 2 * s * u)
        assert (b.buyer < a.seller) == (0 < c * (1 - y) < 2 * s * c)
        for side in (a, b):
            assert min(side.outside, side.seller, side.buyer) >= 0
            p = side.response_threshold()
            if p is not None:
                assert p * side.buyer == pytest.approx((1 - p) * side.seller)
        n += 1
    assert n == 720


def test_backup_changes_quotes(markets):
    g = [gain(hours(1095, m.lag), 165) for m in markets]
    backup = [gain(hours(1095, m.lag + 30), 165) for m in markets]
    for side in accounts(markets, g, 0.25, backup):
        assert side.buyer == 0 < side.seller
        assert side.response_threshold() == 1
    with pytest.raises(ValueError, match="alternative"):
        accounts(markets, (1, 1), 0.25, (0, 2))


def test_delay_and_price_competition(markets):
    def option(day, delay):
        return [gain(hours(day, m.lag + delay), 165) for m in markets]

    for day, critical in ((180, (2.72, 17.72)), (1095, (231.47, 246.47))):
        g = option(day, 0)
        for i, deadline in enumerate(critical):
            early = option(day, deadline - 0.01)
            late = option(day, deadline + 0.01)
            assert accounts(markets, g, 0.25, early)[i].buyer == 0
            assert accounts(markets, g, 0.25, late)[i].buyer > 0
    us, cn = accounts(markets, option(180, 0), 0.25, option(180, 30))
    assert us.seller > cn.buyer and cn.seller < us.buyer
