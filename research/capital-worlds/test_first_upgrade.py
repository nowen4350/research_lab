"""Independent stream, payoff and timing checks for the first-release experiment."""

from fractions import Fraction as Q
from itertools import product

import execution
import first_upgrade as m
import pytest
import service_trade as trade
from service_trade import income


def claims():
    cases = {name: (s, t) for name, s, t in m.shares(m.inputs())}
    return {
        key: (cases["US" + key], cases["CN" + key])
        for key in [f"{i}{j}" for i, j in product(range(3), repeat=2)]
    }


def test_reader():
    x = m.compute()
    assert x == m.read(m.OUT)
    assert len(x["certificates"]) == 11
    assert x["certificates"]["grid"] == [4, 2, 3, 0, 3, 6, 0, 0, 9]
    assert x["certificates"]["window"] == list(range(4, 12))
    assert x["lags"]["35"]["open"] == [1, 1]
    assert x["lags"]["36"]["open"] == [0, 0]
    assert x["lags"]["37"]["strategic"] == [0, 0]
    assert all(row["first_lag"] == 34 for row in x["crossovers"])


def test_stock_dependencies(monkeypatch):
    """The stock calculations must survive withdrawal of unrelated density and age data."""
    original = trade.read
    baseline = (execution.build(), trade.summarize(), m.compute())

    def reduced(path):
        data = original(path)
        if path.name == "vintage.json":
            stock = data["observed"]["stock_2022_25"]
            if change == "earlier":
                stock["CN"][0] += 55
            if change == "latest":
                stock["CN"][3] += 1000
            return {"observed": {"stock_2022_25": stock}}
        if change == "chip" and path.name == "chip-receipts.json":
            data["by_location"]["US"]["2025 Q4"]["tenths_H"][1] += 5000
        return data

    monkeypatch.setattr(trade, "read", reduced)
    monkeypatch.setattr(execution, "read", reduced)
    for change, expected in (
        ("stock_only", (False, False, False)),
        ("earlier", (True, False, False)),
        ("latest", (True, True, True)),
        ("chip", (True, True, True)),
    ):
        values = (execution.build(), trade.summarize(), m.compute())
        assert tuple(a != b for a, b in zip(baseline, values, strict=True)) == expected
        if change in ("latest", "chip"):
            assert values[1]["certificates"]["US11"] != baseline[1]["certificates"]["US11"]
            assert values[2]["at_four"] != baseline[2]["at_four"]


def test_discounted_streams():
    d = m.D
    counter = 0
    for pair, k, lag, rule in product(
        claims().values(), (2, 4, 6, 12, 20, 1000), (0, 1, 35, 36, 37), m.RULES
    ):
        rows = m.two_sides(pair, k, lag, rule)
        early = sum(((1 - d) * d**i for i in range(lag)), Q(0))
        for j, (base, x, y, v, w, world) in enumerate(rows):
            assert x * early + k * base * d**lag - base == v
            assert rows[1 - j][2] * early + k * base * d**lag - base == w
            assert (x + y) * early + k * d**lag - 1 == world
            assert v + rows[1 - j][4] == world
            assert k * (1 - base) > y
            counter += 1
    assert counter == 1620


def test_threshold():
    n = 0
    for a, b in product(range(1, 21), range(1, 21)):
        r, q = Q(a, 20), Q(b, 20)
        for k in range(2, 12):
            p = m.region(r, k, q)
            assert (
                4 * (1 + r) * p
                == (1 - q) * (r * k - r - 2) ** 2 + (q * (r + 2) ** 2 - r**2) * (k + 1) ** 2
            )
            if q * (r + 2) ** 2 >= r**2:
                assert p >= 0
            n += 1
        assert (m.region(r, 1 + 2 / r, q) < 0) == (q < (r / (2 + r)) ** 2)
    assert n == 4000


def test_peak():
    n = 0
    for pair, k in product(claims().values(), (2, 4, 10, 100)):
        for s, t in pair:
            base, now, _ = m.stage(k, s, t, "phased")
            assert base <= now
            for i in range(41):
                q = 1 + Q(i, 40) * (k - 1)
                assert income(q, Q(1), q * s, t) <= now
                n += 1
    assert n == 2952


def test_mix_and_payoffs():
    n = 0
    for rule in ("strategic", "phased"):
        rows = m.two_sides(claims()["11"], 4, 36, rule)
        result = m.mixture(rows)
        assert result is not None
        for i, (_, _, _, v, w, _) in enumerate(rows):
            lo, hi = m.boundary(v, w)
            assert hi - lo < Q(1, 2**60)
            assert result["start_ppb"][1 - i] == round(hi * 10**9) == round(lo * 10**9)
            for p in [lo, hi, Q(0), Q(1)]:
                today = (1 - p) * v + p * (v + w) / 2
                # Waiting forever against a fixed independent hazard until somebody else starts.
                wait = p * w / (1 - (1 - p) * m.D)
                assert (today > wait) == (p in (lo, 0))
                n += 1
    assert n == 16


def test_private_intentions():
    for _, _, _, v, w, _ in m.two_sides(claims()["11"], 4, 36, "open"):
        for i in range(101):
            p = Q(i, 100)
            assert p * w > (1 - p) * v + p * (v + w) / 2
        assert v < 0 < v + (1 - m.D) * Q(4, 100)
        assert w > (1 - m.D) * Q(4, 100)
    assert m.mixture(m.two_sides(claims()["11"], 4, 36, "open")) is None


def test_lag_uncertainty():
    pair = claims()["11"]
    checks = m.uncertainty(pair)
    assert checks["mean_time_weight"] < checks["mean_weight"]
    for rule in m.RULES:
        paths = [m.two_sides(pair, 4, t, rule) for t in (30, 36, 42)]
        for i, (floor, risk, _, mixed) in enumerate(checks["by_rule"][rule]):
            short, known, long = (p[i][3] for p in paths)
            assert round(10**9 * (short + long) / 2) == mixed
            assert (risk > 0) == (known > 0)
            assert (floor == 0) == (rule == "phased")
            if rule == "open":
                assert known < 0 < mixed


def test_outside():
    pair = claims()["11"]
    rows = m.two_sides(pair, 4, 36, "open")
    for i, n in product(range(2), (1, 2, 3, 10)):
        floor, cash, benefit = m.coalition(rows[i], Q(1, 10), n)
        assert cash == Q(6, 1000 * n)
        assert benefit > cash
        assert floor < n * cash
        assert (cash >= floor) == (n == 1 or (n == 2 and i == 0))
        if n == 3:

            def payoff(offer, other, benefit=benefit, floor=floor):
                return benefit - offer if offer + other >= floor else 0

            for other, current in ((0, 0), (2 * floor / 3, floor / 3)):
                for offer in [cash * j / 100 for j in range(101)] + [floor / 3]:
                    assert payoff(offer, other) <= payoff(current, other)


def test_demand():
    cases = claims()["11"]
    tab = m.substitution(cases)
    n = 0
    for k, rows in tab.items():
        x = int(k)
        for elasticity, values in rows.items():
            e = float(Q(elasticity))
            # Recover each holder's demand as a fraction of market spending.
            price = x ** (-1 / e)
            r = (e - 1) / e
            total = x**0.5 if r == 0 else ((1 + x**r) / 2) ** (1 / r)
            for (s, t), entry in zip(cases, values, strict=True):
                flow = total * (price * x * float(s) + float(t)) / (price * x + 1)
                direct = m.gain(flow, float((s + t) / 2), x, 0.9**36)
                assert abs(direct - entry / 10**9) < 0.0000003
                assert (direct > 0) == (entry > 0)
                n += 1
    assert n == 66
    assert max(tab["4"]["251/500"]) < 0 < min(tab["4"]["503/1000"])
    a, b = tab["4"]["201/400"]
    assert a > 0 > b
    assert max(tab["6"]["51/100"]) < 0 < min(tab["6"]["13/25"])


def test_invalid():
    x = claims()["11"]
    for f, args in (
        (m.stage, (0, *x[0], "open")),
        (m.stage, (2, *x[0], "unknown")),
        (m.two_sides, (x, 4, -1, "open")),
        (m.two_sides, ((x[0], x[0]), 4, 5, "open")),
        (m.boundary, (-1, 2)),
        (m.gain, (1, 2, 4, 3)),
        (m.coalition, ([], 0, 1)),
    ):
        with pytest.raises(ValueError):
            f(*args)
