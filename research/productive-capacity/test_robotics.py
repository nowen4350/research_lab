"""Audit the two denominators, lost time and the change in the preferred pick policy."""

from fractions import Fraction

import pytest
from robotics import LEDGER, RESULTS, Events, comparison, results, workcell

from data.evidence import read

CONTROL = Events(22_310, 8_400)
TREATMENT = Events(18_015, 8_900)


def test_two_experiments_stay_separate():
    docs = read(LEDGER)["documents"]
    assert workcell(docs["picks.pdf"], "C") == CONTROL
    assert workcell(docs["picks.pdf"], "T") == TREATMENT
    saved = read(RESULTS)
    assert results(docs) == saved
    assert saved["fleet_failure_drop_pp"] == pytest.approx(
        100 * (89_378 / 1_158_353 - 72_789 / 1_160_005)
    )
    assert saved["workcell"]["relative_miss_drop_pct"] == pytest.approx(100 * 4295 / 22_310)


def test_miss_denominator_and_multi_precision_matter():
    doc = read(LEDGER)["documents"]["picks.pdf"]
    control = next(c for c in doc["checks"] if c["page"] == 7 and c["text"].startswith("C "))
    control["text"] = control["text"].replace("0.84%", "0.840%")
    with pytest.raises(ValueError, match="precision"):
        workcell(doc, "C")
    doc["checks"] = [c for c in doc["checks"] if "1M" not in c["text"]]
    with pytest.raises(ValueError, match="denominator"):
        workcell(doc, "C")


def test_strict_tie_and_rescaling_of_recovery_times():
    for miss in (1, 3, 11):
        for hundredths in (858, 859, 860):
            multi = miss * Fraction(hundredths, 100)
            saving = CONTROL.hours(miss, multi) - TREATMENT.hours(miss, multi)
            assert saving == Fraction(miss * (859 - hundredths), 200)


def test_rounding_envelope_covers_every_integer_difference():
    cases = read(RESULTS)["scenario"]["recovery_cycles"]
    assert len(cases) == 3
    for case in cases.values():
        miss, multi = case["cycles_per_miss"], case["cycles_per_multiple_pick"]
        savings = [(4295 * miss - n * multi) / 1000 for n in range(400, 601)]
        assert [min(savings), max(savings)] == case["hours_saved_rounding_bounds"]
        assert all(value > 0 if multi / miss == 6 else value < 0 for value in savings)


def test_both_policies_speed_up_but_the_buyer_switches_back():
    fast = comparison(CONTROL, TREATMENT, 1, 6)
    faster = comparison(CONTROL, TREATMENT, Fraction(1, 2), 6)
    for arm in ("control_per_hour", "treatment_per_hour"):
        assert faster[arm] > fast[arm]
    assert fast["hours_saved"] == 1.295
    assert faster["hours_saved"] == -0.8525


def test_concurrent_dispatch_and_instant_recovery():
    capped = comparison(CONTROL, TREATMENT, 1, 6, 900)
    assert capped == {"control_per_hour": 900, "treatment_per_hour": 900, "hours_saved": 0}
    # Only treatment can fill a dispatch slot at this speed.
    partly = comparison(CONTROL, TREATMENT, 1, 6, 933)
    assert partly["treatment_per_hour"] == 933
    assert 0 < partly["hours_saved"] < 1.295
    assert CONTROL.hours(0, 0) == TREATMENT.hours(0, 0) == 1000
    with pytest.raises(ValueError):
        CONTROL.hours(1, 6, 0)
    with pytest.raises(ValueError):
        TREATMENT.hours(-1, 6)


def test_serial_delay_is_per_attempt():
    delays = results(read(LEDGER)["documents"])["scenario"]["serial_delay_us"]
    assert delays == [2502, 4662, 6822]
    # The nominal saving is entirely consumed by 4.662 ms on each of 1M parcels.
    gap = CONTROL.hours(1, 6) - TREATMENT.hours(1, 6)
    assert gap == Fraction(4662 * 1_000_000, 3_600_000_000)
    assert 2502 < 4662 < 5000 < 6822
