from collections import Counter
from fractions import Fraction
from itertools import product

import pytest

from data.evidence import read
from research.leverage.throughput import (
    RESULTS,
    analysis,
    compare_proof,
    installations,
    labor,
    lost_volume,
    plant_test,
    projects,
    ranking,
    recovery,
    score,
)


def test_selected_projects():
    data = read(RESULTS)
    actual = analysis(data["tables"])
    assert actual == data["results"]
    compare_proof(actual, data["tables"]["coaters"])
    periods = actual["periods"]
    assert [p["n"] for p in periods.values()] == [9, 8, 10]
    assert sum(p["post_longer"] for p in periods.values()) == 26
    assert periods["2025-02"]["post_exceeds_2023_total"] == 6
    assert Counter(p[3] for p in actual["matched_pairs"]) == {"tie": 2, "same": 2, "reversed": 5}
    assert actual["mixer_days"] == {
        "dispatch_to_commission": 184,
        "commission_to_acceptance": 54,
        "launch_to_acceptance": 22,
    }


def test_coater_sensitivity():
    j = read(RESULTS)["results"]["november"]
    assert j["yichun_months"] == [7.4, 11.4, 18.8]
    assert j["fuding_months"] == [6.3, 18.05, 24.35]
    assert min(j["all_pair_gaps"]) == 5
    assert j["gap_equal_revenue"] == 6.07
    assert j["gap_months"] == 5.55
    # Speeding only the first stage by 80% leaves the slower site behind.
    assert 630 * 20 + 1805 * 100 > 1880 * 100 > 630 * 10 + 1805 * 100


def test_coarsening_bounds_are_sharp():
    # Brute force all two-label refinements, in hundredths of GWh.
    count = 0
    for a, b, x, y in product(range(1, 6), repeat=4):
        for scale in [1, Fraction(b + y, a + x)]:
            losses = []
            for i, j in product(range(x + 1), range(y + 1)):
                diff = [p * scale - q for p, q in zip([a, i, x - i], [b, j, y - j], strict=True)]
                losses.append(sum(max(0, d) for d in diff))
            assert lost_volume({"firm": a}, {"firm": b}, a + x, b + y, scale) == [
                round(float(t / 100), 6) for t in (min(losses), max(losses))
            ]
            count += 1
    assert count == 1250


def test_table_alignment():
    ranks = read(RESULTS)["tables"]["installed_001_gwh"]
    r = installations(ranks)
    assert r["matched"] == 13 and r["beat_market"] == 9
    assert r["contractions_gwh"] == [14.95, 27.74]
    assert r["from_constant_shares_gwh"] == [26.513191, 40.84004]
    assert r["incompatible_differences_gwh"] == [2.07, -0.798]
    assert r["gwh_change"]["比亚迪"] == -12.95
    assert r["rounding_only"][0] > 0.76
    assert r["rounding_only"][1] < 0.78


def test_measurement_scope_and_timing():
    r = labor()
    assert r["ev_per_end_pct"] > 0 > r["ev_per_midpoint_pct"]
    assert r["all_per_midpoint_pct"] > 0
    assert r["ev_per_mean_pct_range"][0] < 0 < r["ev_per_mean_pct_range"][1]
    a, b, c, d = r["employees"]
    for i in range(1001):
        gain = 1113 * ((1000 - i) * a + i * b) > 763 * ((1000 - i) * c + i * d)
        assert gain == (i >= 973)


def test_plant_errors():
    p = plant_test()
    assert p["aggregate_by_year"] == [[2023, 7, 9.5622], [2024, 12.3, 9.1456]]
    assert all(r["error_bounds"][0] * r["error_bounds"][1] > 0 for r in p["test"])
    assert p["mae_gwh"]["use_all_added"] < p["mae_gwh"]["same_use"]
    # Rounding the two annual inputs changes magnitudes, not error signs.
    data = p["gwh_capacity_output_pct_2022_24"]
    for r in p["test"]:
        i = r["year"] - 2022
        cap, _, _ = data[r["plant"]][i]
        old_cap, old_output, _ = data[r["plant"]][i - 1]
        assert (cap * old_output / old_cap - r["q"]) * (r["same_use"] - r["q"]) > 0


def test_downtime_and_calendar():
    a = Fraction(935, 1000)
    for t, limit in [(8, 678), (0, 669)]:
        r = recovery(a, 600, t)
        assert r["minimum_per_1000"] == limit
        for k in range(1001):
            clock = 600 * 1000 * 1000
            remaining = clock - 65 * k * (600 - t)
            assert (Fraction(220, remaining) >= Fraction(230, clock)) == (k >= limit)
    assert recovery(a)["fixed_incident_count_share"] < recovery(a)["required_share"]
    assert recovery(Fraction(99, 100))["required_share"] > 1


def test_reject_empty_or_invalid():
    with pytest.raises(ValueError):
        projects("")
    for year in (2025, 2026):
        with pytest.raises(ValueError):
            ranking("", year)
    with pytest.raises(ValueError):
        recovery(1)
    with pytest.raises(ValueError):
        lost_volume({"x": 1}, {"x": 2}, 2, 1, 1)
    with pytest.raises(ValueError):
        lost_volume({"x": 1}, {"y": 2}, 2, 2, 1)


def test_future_protocol():
    assert score()["status"] == "open"
    assert score()["forecast_gwh"] == {"flat": 13.01, "proportional": 18.51, "growth": 21.61}
    assert score("15.76")["closest"] == ["flat", "proportional"]
    assert score("20.06")["closest"] == ["proportional", "growth"]
    assert score("19.21")["closest"] == ["proportional"]
    assert score(0)["closest"] == ["flat"]
    assert score(31)["closest"] == ["growth"]
    with pytest.raises(ValueError):
        score("-1")
