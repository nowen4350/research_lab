"""Adversarial checks for frozen scores, mixture certificates and corrections."""

from fractions import Fraction as F
from itertools import combinations, product
from math import log
from types import SimpleNamespace

import blends
import pressure
import pytest
from risk_rules import BLOCKS, HERE, decide

from data.evidence import read


def test_empty_masks_and_endpoint_probabilities():
    with pytest.raises(ValueError):
        pressure.evaluate([])
    for p in (0, 1, -0.2, 2):
        with pytest.raises(ValueError):
            pressure.logloss(True, p)
    seen = pressure.evaluate([(0, 0.05), (1, 0.8)], True)
    assert seen["calibration"][1] == [1, 0, 0.05]
    assert seen["calibration"][4] == [1, 1, 0.8]
    assert seen["log"] == pytest.approx(-log(0.95 * 0.8) / 2)


def test_minimum_sample_and_strict_splits():
    x = {"context": 0.5, "history": 0.6, "pressure": 0.4, "physical": 0.7, "usa": 0.41, "lead": 0.5}
    blocks = {k: x for k in BLOCKS}
    assert decide(1400, 100, 1000, blocks, x, x, x) == ["supported"] * 4
    assert decide(1399, 100, 1000, blocks, x, x, x) == ["open"] * 4
    assert decide(1400, 99, 1000, blocks, x, x, x) == ["open"] * 4
    tied = {k: 0.25 for k in x}
    assert decide(1400, 100, 999, blocks, tied, tied, tied) == ["failed"] * 3 + ["open"]
    fewer = {k: (x if j < 2 else tied) for j, k in enumerate(BLOCKS)}
    assert decide(1400, 100, 1000, fewer, x, x, x)[1] == "failed"


def test_exact_box_with_negatives():
    for d, n in product(range(1, 18), range(-24, 24)):
        lo, hi = blends.box(n, d)
        assert lo <= F(n * blends.SCALE, d) <= hi <= lo + 1
    with pytest.raises(ValueError):
        blends.box(1, 0)


def test_flip_certificate_against_all_subsets():
    points = [(51, 40), (69, 47), (38, 37), (72, 73), (84, 79), (66, 52)]
    for size in range(1, 7):
        for subset in combinations(points, size):
            pairs = [(a * blends.D // 100, b * blends.D // 100) for a, b in subset]
            if sum(F(q - p, p) for p, q in pairs) >= 0:
                continue
            out = blends.flips(pairs)
            first = min(
                sum(mask)
                for mask in product((0, 1), repeat=size)
                if sum(
                    F(p - q, blends.D - p) if f else F(q - p, p)
                    for (p, q), f in zip(pairs, mask, strict=True)
                )
                > 0
            )
            assert first == out["minimum_changes"]
    with pytest.raises(ValueError):
        blends.flips([(1, 2)])


def test_blend_and_correction_tampering(monkeypatch):
    import sys

    monkeypatch.setattr(sys, "path", [str(HERE.parent / "continuity"), *sys.path])
    import recheck

    raw = read(pressure.TARGET)
    assert pressure.report(raw["inputs"]) == raw
    raw["inputs"]["corrected"]["blends"]["models"]["usa"]["moments"][0] = 10**40
    with pytest.raises(ValueError, match="Brier"):
        pressure.report(raw["inputs"])
    older = read(recheck.TARGET)
    recheck.reproduce(older)
    older["changes"]["declines"]["primary"]["gain"] = -1
    with pytest.raises(ValueError, match="Correction"):
        recheck.reproduce(older)


def test_strict_country_correction(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.parent / "continuity"))
    import repair

    row = {
        "country_trans": "Congo",
        "country_iso2_code": "CG",
        "country_iso3_code": "COD",
        "bgs_statistic_type_trans": "Production",
    }
    key = {"CG": "COG", "CD": "COD"}
    assert repair.reconcile(row | {"bgs_statistic_type_trans": "Trade"}, key) == "out"
    assert repair.reconcile(row | {"country_iso2_code": "zz"}, key) == "outside"
    assert repair.reconcile(row | {"country_iso2_code": "CD"}, key) == "ok"
    with pytest.raises(ValueError):
        repair.reconcile(row | {"country_trans": "Another country"}, key)
    assert repair.reconcile(row, key) == "fixed"
    assert row["country_iso3_code"] == "COG" and repair.reconcile(row, key) == "ok"


def test_quantity_zero_does_not_mean_unknown():
    p = SimpleNamespace(
        values={
            ("Q", 1, 2015, "r"): {"mine": 0, "refinery": 1},
            ("V", 2, 2015, "r"): {"mine": 0, "refinery": 0},
        }
    )
    vals = {(2012, "Q", "refinery"): 5, (2012, "Q", "mine"): 0, (2012, "V", "mine"): None}
    assert pressure.reporting(p, vals) == {
        "mine_nil": 1,
        "mine_unknown": 1,
        "refinery_positive": 1,
        "refinery_absent": 1,
    }
    vals[2012, "V", "mine"] = 1
    with pytest.raises(ValueError):
        pressure.reporting(p, vals)


def test_schedule_traces_different_budgets(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.parent / "continuity"))
    import recheck

    before = {"x": {"A": 1, "B": F(1, 2), "C": F(1, 2)}}
    after = {"x": {"A": 1, "C": 1, "D": 1}}
    assert recheck.compare_assignments(before, after)["x"] == {
        "out": "1/2",
        "in": "3/2",
        "new": 1,
        "removed": 1,
        "modified": 3,
    }
