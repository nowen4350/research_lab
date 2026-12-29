"""Partial weeks and month handling for exporter ledgers."""

from datetime import date

import pytest
from soy_shipping import CHINA, DAY, Load, bounds, changes, dates, first180, reporting_week


def test_same_duration_in_leap_year_and_split_start():
    for y, m, d in [(2017, 1, 1), (2018, 1, 1), (2024, 9, 5), (2025, 9, 5)]:
        start, end = first180(y)
        assert (end - start).days == 179 and (end.month, end.day) == (m, d)
    assert dates(2023, 9, 2)[1] == date(2024, 2, 29)
    t = date(2025, 9, 4)
    assert reporting_week(t, "2024/2025") == (date(2025, 8, 29), date(2025, 8, 31))
    assert reporting_week(t, "2025/2026") == (date(2025, 9, 1), t)
    for wrong in ((t - DAY, "2025/2026"), (t, "2023/2024"), (t, "2024/2026")):
        with pytest.raises(ValueError):
            reporting_week(*wrong)


def test_partial_week_uncertainty_tracks_both_years():
    t = date(2025, 5, 2)
    u = date(2024, 5, 2)
    loads = [
        Load(u - DAY, u, CHINA, 5000),
        Load(u, u, "B", 2000),
        Load(t, t + DAY, CHINA, 6000),
        Load(t, t, "B", 1000),
    ]
    assert changes(loads, (u, u), (t, t)) == [[-5, 6], [-1, -1], [-6, 5]]
    assert changes(loads, (u - DAY, u), (t, t + DAY)) == [1, -1, 0, 1, 1]
    with pytest.raises(ValueError):
        bounds(loads, (t + DAY, t))
    with pytest.raises(ValueError):
        bounds(loads, (t + 2 * DAY, t + 4 * DAY))
