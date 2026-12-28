"""Enumerate every feasible five-year path on a small grid, including closures."""

from itertools import product

import pytest
from bipeds import FILES, GOAL, PEAK, RESULT, build, live, minimum_seed, ramp, verify_anchors

from data.evidence import read


def paths(seed, caps):
    if not caps:
        yield []
        return
    for a in range(caps[0] + 1):
        if a <= 2 * seed:
            for rest in paths(a, caps[1:]):
                yield [a, *rest]


def test_exact_maximum_for_every_calendar():
    checks = 0
    for caps in product(range(3), repeat=5):
        for seed in range(3):
            schedules = list(paths(seed, caps))
            for life in range(7):
                best = max(sum(v[i] for i in range(5) if i + life >= 5) for v in schedules)
                assert live(ramp(seed, caps), life) == best
                checks += 1
    assert checks == 5103


def test_cutoff_at_one_robot():
    assert minimum_seed([PEAK] * 10, 10) == 2000000
    assert sum(ramp(1999999, [PEAK] * 10)) == GOAL - 6
    assert ramp(2000000, [PEAK] * 10) == [4000000, 8000000] + [PEAK] * 8
    assert minimum_seed([PEAK] * 10, 9) is None
    assert minimum_seed([PEAK] * 14, 10) == 125000
    for peak, factor, n in product([PEAK, 20000000], [(2, 1), (3, 2)], [10, 14]):
        rates = [peak] * n
        minimum = minimum_seed(rates, 10, factor)
        assert live(ramp(minimum - 1, rates, factor), 10) < GOAL
        assert live(ramp(minimum, rates, factor), 10) >= GOAL


def test_age_boundary_and_carry():
    assert live([3, 5, 7], 0) == 0
    assert live([3, 5, 7], 2) == 12
    assert live([3, 5, 7], 20) == 15
    assert live([], 20) == 0
    assert live(ramp(100000, [GOAL] * 9), 5) == 99200000
    assert live(ramp(100000, [GOAL] * 9), 6) == 100800000
    assert ramp(23, [50, 0, 999]) == [46, 0, 0]
    with pytest.raises(ValueError):
        ramp(1, [-1])


def test_equivalent_projects():
    result = read(RESULT)
    assert result == build()
    u = result["unitree"]
    assert u["production"] - u["shipped"] == 205
    assert u["shipped"] - u["sold"] == 296
    capacity = sum(u["project"] + [u["project"][-1]] * 5)
    n = u["sites_started_together"]
    assert (n - 1) * capacity < GOAL <= n * capacity
    for rate, count in [
        (75000, u["sites_at_full_rate"]),
        (60000, u["sites_at_four_fifths"]),
        (12000, result["figure_lines"]),
    ]:
        assert (count - 1) * rate < result["annual"] <= count * rate


def test_outlook_is_not_the_production_row():
    docs = read(FILES)["documents"]
    verify_anchors(docs)
    key = next(x for x in docs["unitree.pdf"]["checks"] if x["text"].startswith("产量"))
    key["text"] = "5,511"
    with pytest.raises(ValueError, match="transcription"):
        verify_anchors(docs)
