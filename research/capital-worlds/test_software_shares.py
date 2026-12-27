"""Partial identification from rounded statements, tested with exact generated values."""

from fractions import Fraction as Q
from itertools import product

import pytest
from software_shares import LEDGER, OUT, box, build, envelope, invert, reports, states

from data.evidence import read


def test_accounts():
    data = build()
    assert data == read(OUT)
    f = data["us"]
    s, p, q, *_ = f["nineRateSum"]
    assert (s, p, q) == (2872511, 6758300, 21269495)
    assert f["year"][:3] == [883970, 2086764, 6649359]
    assert f["public"][0] + 1 == sum(f["public"][4:6])
    assert all(134000 < row[-1] < 136000 for row in f["quarters"])
    z = data["china"]
    assert z["nine"]["1"]["upper"] < 100000
    assert z["nine"]["1/2"]["upper"] < f["nineRateSum"][-1]
    assert z["nine"]["1"]["ipLower"] < f["nineRateSum"][-2] < z["nine"]["1"]["ipUpper"]
    assert z["eleven"]["3/4"]["upper"] < f["nineRateSum"][-1] < z["eleven"]["1/2"]["upper"]


def test_roundtrip():
    n = 0
    for s, ds, other, do in product(range(1, 10), range(1, 8), range(10), range(5)):
        t = s + ds
        i0 = s + other
        i1 = t + other + do
        r = invert(200, Q(2), Q(i1, i0), Q(i1, 200), Q(ds, s), Q(ds, i0))
        assert [r[k] for k in ("ip0", "ip1", "s0", "s1", "n0", "n1")] == [
            i0,
            i1,
            s,
            t,
            other,
            other + do,
        ]
        assert i0 * r["old"] == s and i1 * r["new"] == t and r["share"] * 200 == t
        n += 1
    assert n == 3150


def test_box_projections():
    row = reports(read(LEDGER)["documents"])["janJuly"]
    bounds, center = box(row)
    f, *p = row
    count = 0
    for delta in product([-5, -2, 0, 2, 5], repeat=5):
        obs = invert(f, *[Q(a + d, 10000) for a, d in zip(p[:5], delta, strict=True)])
        if abs(obs["delta"] * 10000 - 210) > 5 or abs(obs["contribution"] * 10000 - 120) > 5:
            continue
        for k, (lo, c, hi) in bounds.items():
            assert lo <= obs[k] <= hi
            assert c == center[k]
        count += 1
    assert count > 1000
    assert 19202 < bounds["n1"][0] < 19203
    assert 19336 < bounds["s1"][2] < 19337


def test_weakest_required_overlap():
    a, b = Q(201), Q(302)
    z = Q(3, 10)
    cut = envelope(2000, 4200, a, b, z)["carryThreshold"]
    assert 0 < cut < 1
    assert envelope(2000, 4200, a, b, z, cut)["upper"] == z
    assert envelope(2000, 4200, a, b, z, Q(0))["upper"] == Q(4205, 10000)
    with pytest.raises(ValueError):
        envelope(50, 4200, a, b, z)
    with pytest.raises(ValueError):
        invert(100, 1, 1, 1, 0, 1)


def test_different_vintages():
    record = read(LEDGER)["documents"]
    rec = record["usip.html"]["checks"][-1]
    rec["text"] = rec["text"].replace("839.294", "839.295")
    with pytest.raises(ValueError, match="differ"):
        states(record)
