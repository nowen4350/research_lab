"""Physical horizons, endpoint ties, series identity and the published signatures."""

from datetime import date
from itertools import product

import daily_cover
import gas_series as gas
import pytest
import summer
import summer_report as report


def test_original_comparison_is_unchanged():
    assert summer.lock() == report.read("summer-lock")
    assert summer.lock()["plan"] == report.read("summer-files")["documents"]["plan.html"]["sha256"]
    assert summer.lock()["published"] == 4_143_600_000
    assert summer.lock()["contingency"] == 3_731_520_000
    assert {d.day for d in gas.JULY} == set(range(1, 32))


def test_equality_at_each_cutoff_and_insufficient_dates():
    before = dict.fromkeys(summer.days(2021), summer.S)
    now = dict.fromkeys(summer.days(2022), summer.S)
    flow = dict.fromkeys(gas.JULY, summer.JULY)
    assert summer.score(before, now, flow) == {"cover": False, "reversal": True, "use": False}
    before[date(2021, 6, 1)] += 1
    assert summer.score(before, now, flow)["cover"]
    flow.pop(gas.JULY[-1])
    assert summer.score(before, now, flow)["use"] is None
    flow[gas.JULY[0]] += 1
    now.pop(gas.JULY[0])
    assert summer.score(before, now, flow) == {"cover": None, "reversal": None, "use": True}
    assert not summer.score({}, dict.fromkeys(summer.days(2022), summer.JULY), {})["reversal"]


def test_capacity_cliffs_and_the_launch_day():
    assert [summer.published(date(2022, 6, i)) for i in (19, 20)] == [65_400_000, 45_600_000]
    assert len(gas.span(date(2022, 5, 1), report.START)) == 20
    assert len(gas.span(report.START, date(2022, 9, 1))) == 103
    with pytest.raises(ValueError):
        summer.published(report.START)
    with pytest.raises(ValueError):
        summer.score({}, {}, {date(2022, 6, 30): summer.JULY + 1})


def test_storage_and_opening_are_different():
    # Both calendars offer enough. Only the first can start with empty shelves.
    early = [(9, 3), (0, 4), (4, 4)]
    late = [(0, 4), (9, 3), (4, 4)]
    assert daily_cover.thresholds(early) == (0, 4)
    assert daily_cover.thresholds(late) == (4, 4)
    assert daily_cover.missing(early, 0, 3) == 1
    assert daily_cover.missing(late, 0, 400) == 4
    assert daily_cover.missing(late, 4, 4) == 0
    with pytest.raises(ValueError):
        daily_cover.missing(late, 4, 3)


def test_withholding_today_cannot_reduce_total_lost_demand():
    assert daily_cover.enumerate_short() == {"cases": 7290, "choices": 194859}
    for days in product(((0, 2), (2, 0), (1, 1)), repeat=4):
        previous = daily_cover.missing(days, 0, 3)
        for s in range(1, 4):
            now = daily_cover.missing(days, s, 3)
            assert 0 <= previous - now <= 1
            previous = now
    with pytest.raises(ValueError):
        daily_cover.cover([])
    with pytest.raises(ValueError):
        daily_cover.cover([(-1, 0)])


def test_large_surplus_after_last_use_does_not_create_a_tank_requirement():
    d = [(4, 1), (1, 2), (30, 0)]
    assert daily_cover.thresholds(d) == (0, 1)
    assert daily_cover.cuts(d) == (0, 1)
    assert daily_cover.missing(d, 0, 0) == 1
    assert daily_cover.missing(d, 0, 1) == 0


def observation(**change):
    return dict(
        {
            "periodFrom": "2022-07-01 06:00",
            "periodTo": "2022-07-02 06:00",
            "operatorKey": gas.FI,
            "pointKey": gas.BC,
            "directionKey": "entry",
            "indicator": "Physical Flow",
            "periodType": "day",
            "flowStatus": "Provisional",
            "unit": "kWh/d",
            "isNA": "",
            "value": "12000001",
        },
        **change,
    )


def test_overlapping_days_are_rejected_and_rate_endpoints_exclusive():
    row = observation()
    day = gas.JULY[0]
    assert gas.rows_by_day("july", [row]) == {day: 12_000_001_000}
    with pytest.raises(ValueError, match="overlapping"):
        gas.rows_by_day("july", [row, row])
    rate = observation(indicator="Firm Technical", flowStatus="", periodTo="2022-07-03 06:00")
    assert gas.rows_by_day("firm", [rate]) == dict.fromkeys(gas.JULY[:2], 12_000_001_000)


@pytest.mark.parametrize(
    "bad",
    [
        {"directionKey": "exit"},
        {"unit": "MWh/d"},
        {"flowStatus": "Confirmed"},
        {"indicator": "Allocation"},
        {"indicator": "Firm Technical"},
        {"periodFrom": "2022-07-01 07:00"},
        {"periodTo": "2022-07-03 06:00"},
        {"isNA": "1", "value": ""},
        {"value": "0.0001"},
        {"operatorKey": gas.EE},
    ],
)
def test_wrong_physical_series(bad):
    with pytest.raises(ValueError):
        gas.rows_by_day("july", [observation(**bad)])


def test_an_explicit_referral_is_not_a_zero():
    r = observation(
        pointKey="ITP-00493",
        operatorKey=gas.EE,
        flowStatus="",
        isNA="1",
        value="",
        periodFrom="2022-07-01 01:00",
        periodTo="2022-07-02 01:00",
        itemRemarks="Conexus is providing data",
    )
    assert gas.rows_by_day("luhamaa", [r]) == {gas.JULY[0]: None}
    with pytest.raises(ValueError, match="referral"):
        gas.rows_by_day("luhamaa", [dict(r, value="0")])


def test_rounding_and_an_altered_aggregate():
    assert gas.wh("0.123") == 123
    with pytest.raises(ValueError):
        gas.as_kwh({gas.JULY[0]: 123})
    rec = report.read("summer-result")
    report.verify_public(rec)
    rec["loads"]["2022"]["P"]["miss"] += 1
    with pytest.raises(ValueError, match="July arithmetic"):
        report.verify_public(rec)
