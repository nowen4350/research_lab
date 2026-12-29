"""Failure cases for clocks, eligibility, historic assignments and strategic comparisons."""

import io
from itertools import product
from pathlib import Path
from zipfile import ZipFile

import pytest
from retaliation_data import PRIVATE, check_vintage, digest
from retaliation_inputs import canada_table, check
from retaliation_predict import (
    continuation,
    exposure,
    group_rates,
    logit,
    opportunities,
    scores,
    verify_lock,
)
from trade_signal_data import Market, Route


def market(kg=100_000, other=500_000):
    return Market.build({842: Route(200_000, kg), 54: Route(800_000, other)})


def test_vintage_rejects_later_member():
    f = io.BytesIO()
    with ZipFile(f, "w") as z:
        z.writestr(
            "Readme.txt",
            "Version: 202501\nRelease Date: 2025 01 30\ni: exporter\n"
            "j: importer\nk: product\nValues in thousand USD and quantities in metric tons.\n",
        )
        z.writestr("BACI_HS17_Y2024_V202501.csv", "")
        with pytest.raises(ValueError, match="later ZIP"):
            check_vintage(z, "202501")
        with pytest.raises(ValueError, match="release"):
            check_vintage(z, "202401b")


def test_listing_items(tmp_path):
    x = tmp_path / "x.html"
    line = "<tr><td>0301.11.22</td><td>Excludes 0301.11.33</td></tr>"
    x.write_text("<tr><th>Tariff Item</th></tr>" + line)
    assert canada_table(x) == {"03011122"}
    x.write_text(line * 2)
    with pytest.raises(ValueError, match="repeated"):
        canada_table(x)
    with pytest.raises(ValueError, match="Bad input"):
        check(tmp_path, ["x.html"], {"x.html": {"bytes": x.stat().st_size, "sha256": "bad"}})
    with pytest.raises(ValueError):
        check(tmp_path, [], {})


def test_reject_leakage_and_tampering():
    assert Path(".local/retaliation-transfer/v1") == PRIVATE
    assert digest({"a": 0, "b": 1}) == digest({"b": 1, "a": 0})
    assert digest({"a": 0}) != digest({"a": 1})
    with pytest.raises(ValueError, match="Commitment"):
        verify_lock({"files": {}}, {}, {})
    with pytest.raises(ValueError, match="Commitment"):
        verify_lock({"files": {}}, {}, {"files": {}})


def test_flags_use_importer_and_exporter_separately():
    s = exposure(market(), market(other=100_000), (500_000, 200_000))
    assert s["s"] == 0.2 and s["t"] == 0.4
    assert s["market_fallback"] == s["seller_fallback"] == 0
    assert exposure(market(other=None), None, (500_000, 200_000))["market_fallback"]
    assert exposure(market(), None, (500_000, None))["seller_fallback"]
    assert exposure(market(kg=None), None, (500_000, None))["n"] == 1
    with pytest.raises(ValueError):
        exposure(market(), None, (100, 200_000))
    with pytest.raises(ValueError):
        exposure(market(), None, (500_000, 10_000))


def test_net_growth_and_cutoff():
    d = {
        2017: {"k": market()},
        2018: {"k": market(70_000, 530_000)},
        2019: {"k": market(50_000, 529_999)},
        2020: {"k": market(20_000, None)},
    }
    assert opportunities(d, "k", 2018) == dict(
        at_risk=1, falls=1, weighed=1, full=1, later=0, kept=0
    )
    assert opportunities(d, "k", 2020) == dict(
        at_risk=3, falls=2, weighed=1, full=1, later=1, kept=0
    )
    d[2019].clear()
    assert opportunities(d, "k", 2018)["full"] == 1
    assert opportunities(d, "k", 2020)["later"] == 0


def test_distinct_industries_and_past_only():
    rows = [
        {"kind": k, "naics": "123456", "family": "0001", "prior": p, "usd": 1}
        for k, p in (("made", 1), ("made", 0), ("mine", 0))
    ]
    group_rates(rows)
    assert [r["i"] for r in rows] == [0.5, 0.5, 0]


def test_separate_reward_from_relief():
    assert -20 < logit(0) < logit(1e-8) < 0 < logit(1 - 1e-8) < logit(1) < 20
    count = 0
    for i, j in product(range(101), repeat=2):
        v, p = i / 100, j / 100
        n = v - 2.5 * (0.1 + 0.9 * p)
        assert abs(continuation(v, n) - (n + v - 0.16 * v * n)) < 1e-14
        assert abs(continuation(v, n) - continuation(v, n, reward=0) - v) < 1e-14
        count += 1
    assert count == 10201 and continuation(1, 1, 0.2) == 3.1
    for a in (-0.1, 1.1):
        with pytest.raises(ValueError):
            continuation(a, 1)
        with pytest.raises(ValueError):
            logit(a)
    with pytest.raises(ValueError):
        continuation(0.5, 1, 0)


def test_no_guess_for_missing_weights():
    r = exposure(market(other=None), None, (900_000, 1_000_000))
    r.update(food_consumer=1, i=0.65, prior=2)
    z = scores(r)
    assert "supply" not in z
    assert abs(z["game"] - z["linear"] - z["relief"]) < 2e-9
    r.update(loss=0.2, coverage=0.8, band_prior=0.4, weighed=0, full=0, local_full=0.5)
    w = scores(r)
    assert w["actual"] == w["control"]
    assert w["supply"] == w["control"]
    assert w["risk_only"] < w["control"] < w["cover_only"]
