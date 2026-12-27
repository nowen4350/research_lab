"""Check synthetic counterfactuals and arithmetic independently of source replay."""

from itertools import combinations, product
from math import log

import pytest
from autonomy import (
    RESULT,
    WORLDS,
    build,
    capacity,
    changes,
    compare_time,
    models,
    other_certificates,
    scores,
    search,
)

from data.evidence import read


def test_histories_and_discriminating_orders():
    for orders in product(range(10), repeat=3):
        assert len({tuple(build(w, orders)) for w in WORLDS}) == 1
    for n in range(17):
        end = {build(w, [1, 2, 4, n])[-1] for w in WORLDS}
        assert len(end) == 1 + (n > 0) + (n >= 5)
    assert build("stock", [0, 1, 2, 4, 3]) == [1, 1, 2, 4, 8, 8]
    assert build("flow", [1, 2, 4, 0, 8]) == [1, 2, 4, 8, 8, 12]


def test_minimax_radius():
    paths, rule = capacity()
    assert all(p[:4] == [1, 2, 4, 8] for p in paths.values())
    errors = [(max(abs(p[-1] - guess) for p in paths.values()), guess) for guess in range(1025)]
    assert min(errors) == (rule["worst_absolute_error"], rule["midpoint"]) == (508, 516)
    assert rule["fourth_stocks"] == [8, 12, 13]


def test_all_small_menus():
    # Simulate sampling a set and checking the top one or two directly.
    cases = 0
    for size in range(1, 9):
        for good in range(size + 1):
            for errors in range(size + 1 - good):
                roster = [1] * good + [2] * errors + [0] * (size - good - errors)
                for n in range(1, size + 1):
                    wins = []
                    for sample in combinations(roster, n):
                        order = sorted(sample, reverse=True)
                        wins.append([order[0] > 0, order[0] == 1, 1 in order[:2], 1 in order])
                    actual = [
                        round(100 * sum(row) / len(row), 6) for row in zip(*wins, strict=True)
                    ]
                    assert list(search(n, size, good, errors).values()) == actual
                    cases += len(wins)
    assert cases == sum((s + 2) * (s + 1) // 2 * (2**s - 1) for s in range(1, 9)) == 18778


def test_full_menu_and_control():
    actual, sim = scores(10, True)
    assert sum(a != b for a, b in zip(actual, sim, strict=True)) == 1
    assert actual[sim.index(max(sim))] == 0
    assert scores(10, False) == (actual, actual)
    assert search(1000)["good_in_first_two_pct"] == 100
    assert search(1000, errors=2)["good_in_first_two_pct"] == 0


def test_reject_bad_assumptions():
    for f, args in [
        (build, ("wish", [])),
        (build, ("stock", [True])),
        (build, ("stock", [-1])),
        (scores, (1000, False)),
        (search, (0,)),
        (search, (True,)),
        (search, (2, 3, 2, 2)),
        (search, (5, 4, 1, 0)),
        (changes, ({"1800": [1, 2]},)),
        (changes, (dict.fromkeys(["1800", "1900", "2000"], [1, 2]),)),
    ]:
        with pytest.raises(ValueError):
            f(*args)


def test_distinguish_stage_means_and_check_endpoints():
    saved = read(RESULT)
    assert saved == models(saved["inputs"])
    comparison = compare_time(saved["inputs"]["portfolio"])
    assert comparison["overall_months"] == 730
    assert comparison["cycle_per_program"] == round(254 / 42, 3)
    assert comparison["sum_of_stage_means"] == round(33 / 11 + 221 / 31, 3)
    forecast = (255 / 1.1) ** (log(100) / log(32)) * 255
    assert saved["lighting"]["extrapolated_over_actual_2000"] == round(forecast / 13000, 5)
    assert (
        changes({"1800": [4, 2], "1900": [2, 4], "2000": [1, 8]})["extrapolated_over_actual_2000"]
        == 1
    )


def test_certificate_tracks_scenario_changes():
    ads, robots = [read(RESULT.parent / (name + ".json")) for name in ("adobe", "robotics")]
    ads["scenarios"]["initial"]["outside_cents"] += 1
    assert other_certificates(ads, robots)["initial"][0] == 31
    robots["scenario"]["serial_delay_us"][1] += 0.5
    with pytest.raises(ValueError, match="whole units"):
        other_certificates(ads, robots)
