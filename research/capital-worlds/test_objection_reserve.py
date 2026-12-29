"""Exact combinatorics, dated stock and port accounting. No private data."""

from collections import Counter
from dataclasses import replace
from datetime import date, timedelta
from itertools import combinations
from random import Random
from types import SimpleNamespace

import pytest
from objection_bundle import Bundles, choices, subtotals
from objection_exchange import OUTER, contract, due, precise, witness
from objection_flow import Lot, Rate, allocate, compress
from objection_forms import Need
from objection_harbor import Cell, binned, cuts, overlap
from objection_inputs import Book, Claim
from objection_reserve import corners, prefix, shared
from test_objection_supply import order


def test_packed_counts_against_brute_force():
    rng = Random(202618)
    for _ in range(70):
        values = [rng.randrange(1, 5) for _ in range(10)]
        n = rng.randrange(1, 11)
        target = rng.randrange(1, 25)
        a, b, c = values[:3], values[3:6], values[6:]
        limit_a, limit_b = rng.randrange(10), rng.randrange(10)
        picked = [p for p in combinations(range(10), n) if sum(values[i] for i in p) == target]
        counts = Counter(
            (sum(values[i] for i in p if i < 3), sum(values[i] for i in p if 3 <= i < 6))
            for p in picked
        )
        test = Bundles(a, b, c, n, target)
        assert test.count() == len(picked) == choices(values, n, target)[n][target]
        assert test.count(limit_a, limit_b) == sum(
            q for (x, y), q in counts.items() if x <= limit_a and y <= limit_b
        )
        assert subtotals(a, b + c, n, target) == Counter(
            sum(values[i] for i in p if i < 3) for p in picked
        )
        w = witness(values, n, target)
        if picked:
            assert w in picked
        else:
            assert w is None


def test_no_carries_or_corrupted_counts():
    from math import comb

    count = Bundles([1] * 50, [1] * 50, [1] * 50, 40, 40)
    assert count.count() == comb(150, 40)
    assert count.count(0, 0) == comb(50, 40)
    assert count.count(0, 39) == comb(100, 40) - comb(50, 40)
    assert witness([1, 1], 0, 0) == ()
    with pytest.raises(ValueError):
        count.count(-1, 4)
    with pytest.raises(ValueError):
        choices([2, 1, 2.2], 2, 4)
    with pytest.raises(ValueError):
        witness([-1], 1, 1)


def test_inner_outer_cut_and_merchant_timing():
    start, end = OUTER
    assert (due(start), due(end)) == (19, 16)
    cases = contract()
    first = cases["80"][-1]
    assert first["by"] == "2018-10-01" and first["parcels"] == 2 and first["allowed_t"] == 56000
    assert first["gap_t"] == pytest.approx(1373000 * 2 / 45 - 56000, abs=0.001)
    assert cases["56"][-1]["gap_t"] > first["gap_t"] > cases["100"][-1]["gap_t"] == 0


def test_prefix_checks_early_scarcity():
    a = date(2018, 7, 1)
    b, c = a + timedelta(1), a + timedelta(2)
    rates = [Rate("L", a, b, 2), Rate("L", b, c, 9)]
    ans = prefix(rates, a, [b, c], sites=["L"])["L"]
    assert ans == {"t": 4, "parcel": 1, "before": str(b)}
    with pytest.raises(ValueError):
        prefix(rates, a, [c, b], sites=["L"])


def test_shared_limit_binds_once_per_month():
    a, b, c, d = [date(2018, i, 1) for i in (8, 9, 10, 11)]
    rates = [Rate(s, a, d, 1) for s in ("A", "B")]

    def test(jobs, cap):
        got, err = shared(jobs, rates, cap)
        assert err < 1e-7
        return got

    early = [Lot(a, b, (s,), 20) for s in ("A", "B")]
    assert test(early, 10) == 10
    assert test(early, None) == allocate(compress(early, rates)).served == 40
    assert test(early + [Lot(b, c, ("B",), 40)], 10) == 20
    assert test(early + [Lot(b, d, ("B",), 40)], 10) == 50
    # Even two days across a boundary can access two different caps.
    assert test([Lot(b - timedelta(1), b + timedelta(1), ("B",), 3)], 0.75) == 1.5
    with pytest.raises(ValueError):
        shared(early, rates, -1)
    with pytest.raises(ValueError):
        list(corners(0, 1))


def test_corner_interpolation():
    pts = list(corners(5, 8))
    r, s = 0.23, 0.47
    weights = [(1 - r) * (1 - s), (1 - r) * s, r * (1 - s), r * s]
    assert [
        sum(w * p[i] for w, p in zip(weights, pts, strict=True)) for i in range(3)
    ] == pytest.approx([5 * r, 8 * s, 5 * (1 - r) + 8 * (1 - s)])


def test_customs_geography_and_duplicates():
    a = Cell("7207120050", "JAPAN", "27", "27", "69", 10000, 4000, 2000, 500)
    b = replace(a, entry="01", unlad="28", consumption=7000)
    c = replace(a, origin="CHINA", entry="02")
    d = replace(a, hts="7207110000")
    e = replace(a, entry="01", unlad="00", uncertain=True)
    rows = [a, b, c, d, e]
    z = cuts(rows, {"JAPAN"}, {a.hts})
    assert z["us_t"] == 27 and z["la_either_t"] == 10 and z["la_general_t"] == 4
    assert z["la_any_origin_t"] == 20 and z["la_broad_t"] == 20
    assert z["west_broad_plus_unknown_t"] == 37 and z["la_plus_unknown_t"] == 20
    r = SimpleNamespace(code=a.hts, kg=20000, origins=(a.origin,))
    p = binned([r, r], rows)
    assert p["possible_t"] == 27 and p["max_common"] == 27 / 40 and p["cells"] == 1
    r.origins = ("CHINA", "JAPAN")
    with pytest.raises(ValueError):
        binned([r], rows)


def test_month_overlap_never_uses_negative_revision_as_a_credit():
    a = Cell("7207120050", "JAPAN", "27", "27", "69", 10000, 4000, 2000, 500)
    b = replace(a, consumption=8000)
    excluded = replace(a, origin="MEXICO")
    m = (3000, 0, 0, 0)
    out, negative = overlap([(b, m)], [(a, m), (excluded, m)])
    assert len(out) == 1 and out[0].consumption == 1000 and out[0].duty == 0
    assert negative["broad_kg"] == 7000 and negative["cells"] == 1


def test_exact_match_ignores_only_thickness_and_citations():
    a, b = order(1), order(2)
    f = Need(
        a.req.code, a.req.kg, 0, 1, 80, 45, "YES", ((0.1, 0.2),), ((200, 200), (5, 10), (8, 8))
    )
    a, b = replace(a, form=f), replace(b, form=replace(f, dims=((225, 225), *f.dims[1:])))
    book = Book()
    for i in (1, 2):
        book.flags[i] = ("denied",)
        book.claims[i].append(Claim(100 + i, "factory"))
    assert precise(book, {}, a) == precise(book, {}, b)
    assert precise(book, {}, a) != precise(book, {}, replace(b, form=replace(b.form, past=1)))
    with pytest.raises(ValueError):
        precise(book, {101: SimpleNamespace(ref=8)}, a)
    book.claims[1].append(Claim(103, "factory"))
    assert precise(book, {}, a) != precise(book, {}, b)


def test_reject_corrupt_bundle():
    import json

    from objection_release import artifact
    from objection_study import reserve

    data = json.loads(artifact("reserve").read_text())
    data["exchange"]["one"]["hard"]["ratio"] += 0.001
    with pytest.raises(ValueError):
        reserve(data)
