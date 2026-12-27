"""Measurement choices, frozen rules, rational optimizations and cache parity."""

import csv
import gzip
import io
import json
import zipfile
from fractions import Fraction as Q
from itertools import product

import market_data
import pytest
from market_calls import choose, freeze, movement
from market_metrics import Flow, distance, market, overlap, reallocation, score, strategy, supported
from market_selection import BASE, FIELDS, LOCK, NAMED, amount, destination_inputs, project
from markets import OUT, rebuild
from overlap_bounds import Bin, Branch, lower, verify

from data.evidence import read


def test_frozen_scores():
    x = read(OUT)
    assert rebuild(x["inputs"]) == x
    assert freeze()["prediction_sha256"] == read(LOCK)["protocol"] == x["prediction"]
    assert x["decisions"] == ["failed", "supported", "failed", "supported", "failed"]
    assert x["inputs"]["matrix"]["totals"] == 8380
    assert x["inputs"]["matrix"]["max_gap_usd"] == 17
    assert x["inputs"]["matrix"]["mirrors"] == 33352
    assert x["inputs"]["screen"]["reported"]["call"] == "open"
    assert x["inputs"]["objectives"]["CN"]["wins_ties_losses"][:2] == [[1, 0, 15], [8, 0, 8]]


def test_world_fallback_includes_residual():
    codes = {"US", "CN", "ROW", "AA", "BB"}
    rows = {(s, "AA", "X"): Q(n) for s, n in zip(sorted(codes - {"AA"}), (1, 2, 3, 4), strict=True)}
    base, stats = destination_inputs(codes, rows)
    assert set(base) == {"AA"} and base["AA"][-1] == 10 and stats["checked"] == 0
    rows["AA", "WL", "M"] = Q(11)
    base, stats = destination_inputs(codes, rows)
    assert base["AA"][-1] == 11 and stats["max_gap_million_usd"] == "1"
    del rows["AA", "WL", "M"], rows["ROW", "AA", "X"]
    assert not destination_inputs(codes, rows)[0]
    assert amount("3e-06") == Q(3, 10**6)


def test_reporting_direction_and_ties():
    cells = {
        ("US", "A", "X"): Flow(None, Q(8), Q(5), "M2"),
        ("CN", "A", "X"): Flow(None, Q(1), Q(3), "M2"),
        ("A", "US", "M"): Flow(Q(0), Q(0), Q(5), "R"),
    }
    assert supported(cells, "US", "A") and not supported(cells, "CN", "A")
    assert market(cells, {"A", "B", "CN", "US"}) == {"A": (5, 3)}
    assert choose({"B": [2, 1], "A": [2, 1]}, 1) == {"overlap": ["A"], "sales": ["A"]}
    assert strategy({"B": [2, 1], "A": [2, 1]}, {"B": 2})["call"] == "open"


def test_cost_of_entry_and_fixed_output():
    for a, b, d, x, y, e in product(range(5), repeat=6):
        if not d * e or a + b > d or x + y > e:
            continue
        v = movement(tuple(map(Q, (a, b, d))), tuple(map(Q, (x, y, e))))
        assert v == d * max(0, min(Q(a, d) - Q(x, e), Q(y, e) - Q(b, d)))
        assert 0 <= v <= a
        assert (v > 0) == (a * e > x * d and b * e < y * d)
        assert movement((a, b, d), (Q(0), Q(e), Q(e))) == a
    d = {"A": (Q(6), Q(2), Q(10))}
    z = {"A": (Q(8), Q(9), Q(20))}
    assert score(d, z) == {"A": 2} and score(d, z, True) == {"A": 0}


def test_identity_and_minimum_movement():
    trials = 0
    for a, b, c in product(range(1, 6), repeat=3):
        for k in range(b + c + 1):
            vals = [(Q(a), Q(b)), (Q(6 - a), Q(c))]
            base = {i: (x, y, Q(18)) for i, (x, y) in enumerate(vals)}
            u, v, _, w = overlap(base)
            h = 1 - abs(Q(a, 6) - Q(k, b + c))
            assert w / (u * v) == 1 - abs(Q(a, 6) - Q(b, b + c))
            assert abs(h - w / (u * v)) <= Q(abs(k - b), b + c)
            result = distance(base, set(), h)
            if result:
                assert result["share_shift"] == round(float(abs(h - w / (u * v))), 9)
                trials += 1
    assert trials > 400


def test_capacity_and_floor_over_all_splits():
    trials = 0
    # For normalized overlap include every breakpoint on the common grid of 1/U.
    for u1, u2, c1, c2, r1, r2 in product(range(3), repeat=6):
        u, c = u1 + u2, c1 + c2
        if not u * c:
            continue
        base = {0: tuple(map(Q, (u1, c1, u1 + c1 + r1))), 1: tuple(map(Q, (u2, c2, u2 + c2 + r2)))}
        for fraction in (False, True):
            low, high = reallocation(base, set(), fraction)
            values = set()
            for n in range(u * c + 1):
                x = Q(n, u)
                if x > c1 + r1 or c - x > c2 + r2:
                    continue
                if fraction:
                    values.add(min(Q(u1, u), x / c) + min(Q(u2, u), (c - x) / c))
                else:
                    values.add(min(u1, x) + min(u2, c - x))
            assert low == min(values) and high == max(values)
            locked = reallocation(base, {0}, fraction)
            assert locked[0] == locked[1]
            trials += 1
    assert trials == 1152
    with pytest.raises(ValueError):
        reallocation({0: (2, 1, 2)}, set(), True)


def test_thresholds_in_dollars():
    stress = read(OUT)["inputs"]["stress"]
    d = stress["decision"]
    lo, hi = [Q(*x) for x in d["proof"]]
    assert 51 < lo < 52 < 204 < hi < 205
    assert int(hi * 10**6) + 1 == d["first_whole_dollar_win"]
    assert stress["to_half"]["share_shift"] == 0.075890094
    assert stress["to_2015"]["share_shift"] == 0.023721115


def test_cold_warm_and_changed_cache(tmp_path, monkeypatch):
    root = tmp_path / "work"
    root.mkdir()
    f = io.StringIO()
    out = csv.writer(f)
    out.writerow(FIELDS)
    for year in [2020, 2025]:
        for r, p, flow in (("CN", "AA", "X"), ("AA", "CN", "M"), ("AA", "WL", "M")):
            out.writerow(
                [r, "c", p, "g" if p == "WL" else "c", flow, "SI2", "s", year, 0, 1, "A", "1e-06"]
            )
    with zipfile.ZipFile(root / "data.zip", "w") as z:
        z.writestr(NAMED, f.getvalue())
    assert sorted(project(root, BASE, ["2020", "SI2"])) == [
        ("AA", "WL", "M", "1e-06"),
        ("CN", "AA", "X", "1e-06"),
    ]
    cache = tmp_path / "cache"
    rows = market_data.projection(root, cache)
    assert len(rows) == 6 and len(list(cache.iterdir())) == 1

    def fail(*args):
        raise ValueError("No reusable cache")

    monkeypatch.setattr(market_data, "project", fail)
    assert json.loads(json.dumps(rows)) == market_data.projection(root, cache)
    (path,) = cache.iterdir()
    value = json.loads(gzip.decompress(path.read_bytes()))
    value["rows"].pop()
    path.write_bytes(gzip.compress(json.dumps(value).encode()))
    with pytest.raises(ValueError, match="Damaged"):
        market_data.projection(root, cache)
    monkeypatch.setattr(market_data, "QUERY", "select 1")
    with pytest.raises(ValueError, match="No reusable"):
        market_data.projection(root, cache)


def test_flat_and_linear_certificates():
    bins = [Bin("a", Q(2), Q(4)), Bin("b", Q(3), Q(7)), Bin("c", Q(4), Q(10))]
    best, flat, proof = lower(bins, Q(12))
    assert best == 6
    assert verify(bins, Q(12), best, flat, proof) > 1
    with pytest.raises(ValueError, match="Insufficient"):
        verify(bins, Q(12), best, flat, Q(0))
    with pytest.raises(ValueError, match="Invalid partition"):
        verify(bins, Q(12), best, flat, Branch("a", Branch("a", Q(0), Q(0)), Q(0)))
    with pytest.raises(ValueError, match="Infeasible"):
        lower(bins, Q(22))
    with pytest.raises(ValueError, match="Invalid bin"):
        lower(bins + [bins[1]], Q(5))
