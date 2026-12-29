"""Synthetic interval and vintage tests. No access to undistributed files."""

from itertools import product

import pytest
from soy_arrival import WORLD, bunching, deadline, join, period, span, table, vector
from soy_routes import BR, US


def test_monthly_endpoints_and_absences():
    d = {202411: vector(1, 0, 1), 202412: vector(2, 2, 5), 202502: vector(4, 0, 6)}
    assert period(d, 2024, 12, 2) == vector(5, 2, 10)
    with pytest.raises(KeyError):
        span(d, 2025, 2, 2)
    with pytest.raises(ValueError):
        span(d, 2025, 2, 1)
    d[202501] = vector(5, 0, 5)
    with pytest.raises(ValueError, match="Negative"):
        span(d, 2025, 2, 2)


def test_unknown_day_extremes_are_jointly_attainable():
    def sample(us, br):
        return vector(us * 1000, br * 1000, (us + br) * 1000)

    tiny = [sample(i, j) for i, j in product(range(2), repeat=2)]
    for a, b, x, y in product(tiny, repeat=4):
        bounds = deadline((a, b), ((x,), (y,)))
        cases = []
        for ex, ey in product(tiny, repeat=2):
            if any(ex[i] > x[i] or ey[i] > y[i] for i in (US, BR)):
                continue
            before, after = join(a, ex), join(b, ey)
            loss = max(0, before[US] - after[US])
            gain = max(0, after[BR] - before[BR])
            cases.append((min(loss, gain) // 1000, max(0, loss - gain) // 1000))
        for index, key in enumerate(("filled", "unfilled")):
            vals = [p[index] for p in cases]
            assert bounds[key] == [min(vals), max(vals)]


def test_timing_threshold_from_all_date_shares():
    def unit(v):
        return vector(0, 0, v * 1000)

    core = (unit(5), unit(8))
    edges = ((unit(4), unit(2)), (unit(2), unit(5)))
    # Lose 2 in the first month if both shares are one. Second month at zero.
    assert bunching(core, edges, WORLD) == {"same_fraction": [1, 6], "zero_reachable_ppm": 250000}
    shares = product(range(5), repeat=4)
    smallest = min(
        max(abs(a - b), abs(c - d))
        for a, b, c, d in shares
        if 12 + 2 * b - 4 * a + 5 * d - 2 * c <= 0
    )
    assert smallest == 1
    assert (
        bunching((unit(0), unit(4)), ((unit(0),), (unit(0),)), WORLD)["zero_reachable_ppm"] is None
    )


def test_report_dimension_and_rank_checks():
    mock = """数据来源：中国海关总署
大豆（12019011,12019019,12019020,12019030,12019090）
表 5：2025 年 9 月中国粮食分产品进口量情况（万吨）
9 月当月 1 至 9 月累计
大豆 3.0 10 20 40.0 20 5
表 9：2025 年 9 月中国大豆前十大粮食进口来源地（万吨）
9 月当月 1 至 9 月累计
巴西 2.0 20 10 巴西 15.0 40 30
其他 1.0 30 5 美国 10.0 20 40"""
    ytd, mo = table(mock, 202509)
    assert ytd[WORLD] == 400000000 and ytd[US] == 100000000 and US not in mo
    assert mo[BR] == 20000000
    for wrong in ("2025 年", "万吨", "9 月当月", "15.0", "12019011"):
        with pytest.raises(ValueError):
            table(mock.replace(wrong, "X"), 202509)
