"""Independent charge integration, design limits and checks against the printed figures."""

import json
from fractions import Fraction as F
from itertools import product

import pytest
from buck_boost import (
    HERE,
    RESULTS,
    build,
    classify,
    curve,
    cycle,
    dcm_check,
    digitize,
    peak_charge,
    requirement,
)


def test_maximum_against_direct_current_integral():
    # The integral up to the zero crossing is a trapezoid. The clipped triangle
    # has a different area when the falling current crosses the load early.
    counts = [0, 0]
    for u, load, inductance, f in product(
        range(8, 17), range(4, 13), (10, 12, 16), (F(1, 2), F(3, 5))
    ):
        i = F(load, 10)
        on = F(12, 12 + u) / f
        off = 1 / f - on
        swing = u * on / inductance
        start = i * (on + off) / off + swing / 2
        finish = start - swing
        assert finish > 0
        area = (
            ((start - i) + (finish - i)) * off / 2
            if finish >= i
            else (start - i) ** 2 * inductance / 24
        )
        counts[finish < i] += 1
        row = cycle(u, i, inductance, f, 17)
        assert row["ripple_mv"] == 1000 * area / 17
        assert row["valley_a"] == finish and row["peak_a"] == start
        assert finish >= F(1, 70) and start <= F(87, 25)
        assert row["ripple_mv"] <= F(720) / (f * 17)
    assert min(counts) > 0 and sum(counts) == 486


def test_endpoint_is_not_always_enough():
    trial = cycle(16, F(2, 5), 12, F(1, 2), 3)
    assert trial["endpoint_mv"] < 120 < trial["ripple_mv"]
    assert trial["peak_at"] == F(61, 80)
    assert 0 < trial["valley_a"] < F(2, 5)
    assert peak_charge(F(3), F(3)) == (3, 1)
    assert peak_charge(F(3), F(0)) == (3, 1)


def test_threshold_attained_at_corner():
    for f in [F(9, 20), F(1, 2), F(3, 5)]:
        for margin in (0, 40):
            c = requirement(f, margin)
            assert cycle(8, F(6, 5), 12, f, c)["ripple_mv"] == 120 - margin
            assert cycle(8, F(6, 5), 12, f, c - F(1, 1000))["ripple_mv"] > 120 - margin


def test_reject_mixed_regimes_and_invalid_inputs():
    for i in (0, F(1, 10), F(16, 49)):
        with pytest.raises(ValueError):
            cycle(16, i, 12, F(1, 2), 3)
    with pytest.raises(ValueError):
        requirement(1, 120)
    with pytest.raises(ValueError):
        peak_charge(F(-1), F(2))


def test_lucanu_dwell_condition():
    table = json.loads((HERE / "buck-inputs.json").read_text())["table7"]
    result = dcm_check(table)
    assert round(result["calculated_mv"], 3) == 39.846
    assert result["rows"] == 4 and 1 < result["largest_abs_error_mv"] < 1.2
    for duty in ([], [30], [30, 40, 50, 80]):
        with pytest.raises(ValueError):
            dcm_check(dict(table, duty_pct=duty))


def test_missing_raster_is_not_evidence():
    class Blank:
        def __init__(self, size):
            self.size = size

        def load(self):
            return self

        def __getitem__(self, xy):
            return (255, 255, 255)

        getpixel = __getitem__

    axes = json.loads((HERE / "buck-inputs.json").read_text())["figures"]
    with pytest.raises(ValueError, match="Missing trace"):
        digitize(Blank((1000, 676)), 45, 0.2)
    with pytest.raises(ValueError, match="bias curve"):
        curve(Blank((550, 290)), axes["tdk-bias.pdf"])


def test_sensitivity_and_part_count():
    results = json.loads(RESULTS.read_text())
    meta = json.loads((HERE / "buck-inputs.json").read_text())
    assert build(results["figures"], meta["table7"]) == results
    trace = results["figures"]["trace"]
    bias = results["figures"]["bias"]
    assert trace["cycles"] == 9 and trace["mask_min_mv"] > 75
    assert 15 < trace["slope_min_uf"] < trace["slope_max_uf"] < 21
    assert classify(22, F(9, 20), 40) == 1
    for part in [bias["low_uf"], bias["high_uf"]]:
        assert classify(F(str(part)), F(9, 20), 0) == 3
        assert classify(F(str(part)), F(9, 20), 40) == 4
        for observed in (trace["mask_min_mv"], trace["mask_max_mv"]):
            modeled = 1200 / (3 * part + 0.1)
            assert abs(modeled - observed) < abs(1200 / 66.1 - observed)
