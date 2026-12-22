from itertools import product

import pytest
from lag import SERIES, fit, late_ratio, predictive


def test_mixture_and_extrapolation():
    assert predictive(1, 1, 1) == [0, 5]
    for proposed in (0.5, 2):
        early = late_ratio(0.87, 0.25, proposed)
        assert 0.75 * early + 0.25 * proposed == pytest.approx(0.87)
    with pytest.raises(ValueError):
        late_ratio(0.87, 0.25, 4)


def test_table_totals_and_rounding_limits():
    assert [sum(n for n, _ in rows) for rows in SERIES.values()] == [72, 169, 98, 227]
    for *before, after in SERIES.values():
        lo, hi = fit(before, after)["rounding_range"]
        for a, b, c in product((-0.005, 0.005), repeat=3):
            history = [(n, r + offset) for (n, r), offset in zip(before, (a, b), strict=True)]
            forecast = fit(history, (after[0], after[1] + c))
            assert lo <= forecast["mean"] <= hi
