"""Disclosure bounds, dated jobs and import margin checks on synthetic data."""

import json
import sys
from datetime import date, timedelta
from itertools import product
from random import Random
from types import SimpleNamespace as Box

import objection_capture
import pytest
from objection_cargo import date_range, interval, missing_month, reserve
from objection_csi import FIRST_RESPONSE, LAST_RESPONSE
from objection_flow import Lot, Rate, compress, frontier
from objection_line import LOCATION, bounded, cadence, density, window
from objection_pairing import checks, compare_specs, fractions
from objection_range import BASE_T, BUFFER_T, ERR_T, cover
from objection_release import artifact
from objection_sequence import ALLOY, PLAIN, SHARED, VALLEY, assign, margins, schedules
from objection_study import cargo, pairing


def test_missing_shares_are_not_multiple_masses():
    for ss in product([0, 0.15, 1, None], repeat=3):
        r = fractions(50, ss[0], ss[1:])
        cases = []
        for x, y, z in product(*[[0, 1] if q is None else [q] for q in ss]):
            cases.append(50 * max(0, x + max(y, z) - 1))
        assert r == pytest.approx([min(cases), max(cases)])
    assert fractions(1, 0.5, [0.5, 0.5]) == (0, 0)
    for args in [(-1, 0, [1]), (10, 2, [1]), (1, None, []), (23, 0.3, [1.1])]:
        with pytest.raises(ValueError):
            fractions(*args)


def test_incompatible_missing_and_zero_axes():
    normal = ((0, 0.3), (0, 0))
    assert compare_specs(normal, ((0.3, 0.4), (0, 0)))[0] == "overlap"
    assert compare_specs(normal, ((None, 1), (0.1, 0.2)))[0] == "disjoint"
    assert compare_specs(normal, ((0, 0.3), (None, 0)))[0] == "uncertain"
    assert compare_specs(normal, ((0, 3), (0, 0)), chem=True)[0] == "uncertain"
    assert compare_specs(((None, None),), ((None, None),)) == ("absent", 0)
    with pytest.raises(ValueError):
        compare_specs((), normal)


def test_manufacture_precedes_shipping():
    a = Box(dims=((0, 1),) * 3, other_axes=((None, None),) * 6, chem=((0, 0.1),) * 24, lead=77)
    b = Box(**vars(a), ship=70, make=60, transit=7, history="NO", similar="")
    z = checks(a, b)
    assert z["fast_exact"] and z["fast_full_chemistry"] and not z["all_33_and_fast"]
    assert not z["fast_make_by_56"] and not z["fast_no_similar"] and not z["within_56"]
    b.make, b.ship = 48, 49
    assert checks(a, b)["within_56"]
    b.make = 52
    assert not checks(a, b)["delivery_numeric"]
    a.dims = b.dims = ((0, 0),) * 3
    assert not checks(a, b)["comparable"]


def test_capture_two_pass_order(monkeypatch, tmp_path):
    m = objection_capture
    calls = []
    monkeypatch.setattr(sys, "argv", ["capture", "--root", str(tmp_path), "--live"])
    monkeypatch.setattr(m, "LOCAL", tmp_path)
    monkeypatch.setattr(m, "snapshot", lambda root: None)
    monkeypatch.setattr(m, "panel", lambda book: ([0], [1, 2]))
    monkeypatch.setattr(m, "retrieve", lambda path, docs: calls.append((path.name, docs)))
    monkeypatch.setattr(m, "capture", lambda docs, path: calls.append((path.name, docs)))
    monkeypatch.setattr(m, "missing", lambda path, docs: docs[1:])
    monkeypatch.setattr(m, "pack", lambda path, docs, out: None)
    m.main()
    assert calls == [("capture-paired.tar.xz", [1, 2]), ("capture-paired2.tar.xz", [2])]


def test_calendar_intersections_and_unions():
    for ym in (1808, 1809, 1812, 1901, 1906, 1907):
        for lead in (56, 80):
            lo, hi = date_range(ym)
            a = max(lo, FIRST_RESPONSE + timedelta(lead))
            b = min(hi, LAST_RESPONSE + timedelta(365))
            outer = interval(ym, lead, False, True)
            inner = interval(ym, lead, True, True)
            if b < a:
                assert inner is outer is None
                continue
            assert inner[0] == max(LAST_RESPONSE, b - timedelta(lead)) and inner[1] == a
            assert outer[0] == a - timedelta(lead) and outer[1] == b
    with pytest.raises(ValueError):
        interval(1907, 30, True, True)
    with pytest.raises(ValueError):
        date_range(1813)


def test_derived_month_and_revision():
    a = {"a": [4] * 4 + [2] * 4}
    b = {"a": [9] * 4 + [2] * 4, "b": [3] * 4 + [1] * 4}
    assert missing_month(a, b) == {"a": [7] * 4 + [3] * 4, "b": [2] * 4 + [2] * 4}
    with pytest.raises(ValueError):
        missing_month(b, a)


def test_move_is_only_in_marginal_timing():
    table = {
        (1809, "MEXICO", ALLOY): 13,
        (1810, "MEXICO", PLAIN): 17,
        (1902, "MEXICO", ALLOY): 27,
        (1812, "JAPAN", ALLOY): 40,
    }
    a, b = [assign(table, 20, order) for order in (True, False)]
    assert margins(a) == margins(b)
    assert margins(a)[0] == table
    assert (1809, "MEXICO", ALLOY, SHARED) in a and (1809, "MEXICO", ALLOY, VALLEY) in b
    assert sum(t.demand for t in schedules(b, day=2)) == sum(table.values())
    with pytest.raises(ValueError):
        assign(table, 41, True)
    with pytest.raises(ValueError):
        assign({(1812, "other", ALLOY): 1}, 0, True)


def test_all_extreme_dispatches_against_reserve():
    rng = Random(1229)
    a = date(2018, 10, 1)
    b = a + timedelta(4)
    dates = [a + timedelta(t) for t in range(5)]
    for _ in range(18):
        orders = []
        for origin in ("JAPAN", "JAPAN", "MEXICO", "MEXICO"):
            start, stop = sorted(rng.sample(dates, 2))
            orders.append((start, stop, origin, rng.randint(1, 10)))
        rates = [Rate(site, a, b, rng.randint(1, 9)) for site in ("gary", "granite", "valley")]
        worst = min(
            frontier(
                compress([reserve([o], k)[0] for o, k in zip(orders, mix, strict=True)], rates)
            )["ratio"]
            for mix in product(("restrictive", "shared"), repeat=4)
        )
        assert frontier(compress(reserve(orders, "all"), rates))["ratio"] == pytest.approx(worst)
    with pytest.raises(ValueError):
        reserve([(a, b, "unknown", 2)], "all")


def test_constant_density_against_subsets():
    rng = Random(517)
    first = date(2018, 1, 1)
    days = [first + timedelta(j) for j in range(15)]
    for _ in range(40):
        jobs = [Lot(*sorted(rng.sample(days, 2)), LOCATION, rng.uniform(1, 10)) for _ in range(7)]

        def required(xs):
            days = {j for x in xs for j in range((x.start - first).days, (x.end - first).days)}
            return 365 * sum(x.demand for x in xs) / len(days)

        expect = max(required([x for j, x in enumerate(jobs) if i >> j & 1]) for i in range(1, 128))
        assert density(jobs)["annual_t"] == pytest.approx(expect, abs=1e-6)
    with pytest.raises(ValueError):
        density([])


def test_allowance_order_against_all_partial_calls():
    origin = date(2018, 6, 1)
    items = [
        Box(day=origin + timedelta(t), tonnes=q, kind=k)
        for t, q, k in [(0, 2, "A"), (60, 1, "A"), (62, 1, "B"), (80, 3, "A"), (250, 1, "B")]
    ]

    def cap(batch):
        return sum(min(2, sum(x.tonnes for x in batch if x.kind == g)) for g in ("A", "B"))

    values = bounded(items, cap)
    for key, value in values.items():
        ratios = []
        for calls in product(*[range(int(x.tonnes) + 1) for x in items]):
            chosen = [
                Box(**(vars(r) | {"tonnes": q})) for q, r in zip(calls, items, strict=True) if q
            ]
            if not chosen or cap(chosen) < sum(calls):
                continue
            jobs = [
                Lot(*window(r, outer=key == "wide", inner=key == "tight"), LOCATION, r.tonnes)
                for r in chosen
            ]
            ratios.append(density(jobs)["annual_t"])
        assert value["annual_t"] == max(ratios)
    with pytest.raises(ValueError):
        bounded(items, lambda batch: 12)
    with pytest.raises(ValueError):
        window(items[0], outer=True, inner=True)


def test_clock_single_and_joint():
    a = Box(day=date(2018, 6, 1), tonnes=1500)
    record = (a, None, Box(lead=150, shipments=5), Box(ship=60, make=50, transit=7))
    assert density(cadence([record], "buyer"))["annual_t"] < 1700
    assert density(cadence([record], "seller"))["annual_t"] == 2190
    assert density(cadence([record] * 3, "buyer"))["cut_t"] == 4500
    with pytest.raises(ValueError):
        cadence([record], "unknown")


def test_rate_continuum_closes_or_fails():
    valid = cover(range(100, 800), 250, lo=BASE_T + 150000, hi=BASE_T + 250000)
    assert valid and valid[-1][1] == BASE_T + 250000
    for lo, hi, v in valid:
        assert lo - BASE_T - v * 1000 * 19 / 45 >= BUFFER_T + ERR_T - 1e-6
        assert BASE_T + (v + 250) * 1000 * 16 / 45 - hi >= BUFFER_T + ERR_T - 1e-6
    assert cover([500], 50, lo=BASE_T + 150000, hi=BASE_T + 250000) == []
    with pytest.raises(ValueError):
        cover([500], 0)


def test_public_tampering():
    c = json.loads(artifact("cargo").read_text())
    c["sequence"]["all"]["late_outer"]["ratio"] = 1.1
    with pytest.raises(ValueError, match="Sequencing"):
        cargo(c)
    p = json.loads(artifact("pairing").read_text())
    p["china"]["by_stage"]["no_slower"][0] += 1
    with pytest.raises(ValueError, match="Origin"):
        pairing(p)
    p = json.loads(artifact("pairing").read_text())
    p["line"]["batch"]["three"]["rates"]["buyer"]["days"] += 1
    with pytest.raises(ValueError):
        pairing(p)
