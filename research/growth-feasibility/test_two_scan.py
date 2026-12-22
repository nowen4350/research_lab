"""Offline checks on invented populations."""

import random
from math import sqrt
from statistics import NormalDist

import pytest
from two_scan import (
    POPULATIONS,
    calibrate,
    estimate,
    gap_needed,
    moments,
    posterior,
    rate_error,
    tail,
)


def test_estimate_and_required_gap():
    rate, low, high = estimate(3, 12, gap=2, noise=0.25)
    assert rate == pytest.approx(1)
    assert high - rate == pytest.approx(rate - low)
    gap = gap_needed(0.25, 0.5)
    _, low, high = estimate(1, 1, gap, 0.25)
    assert high - low == pytest.approx(1)
    assert rate_error(0.25, 4) == pytest.approx(rate_error(0.25, 2) / 2)


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf")])
def test_invalid_inputs(bad):
    for args in [(bad, 1, 1, 1), (1, bad, 1, 1), (1, 1, bad, 1), (1, 1, 1, bad)]:
        with pytest.raises(ValueError):
            estimate(*args)


def test_interval_coverage_from_noisy_sizes():
    rng, covered = random.Random(4), 0
    for _ in range(10_000):
        rate = rng.gauss(1, 0.6)
        first, second = (2 ** (x + rng.gauss(0, 0.25)) for x in (3, 3 + 1.5 * rate))
        _, low, high = estimate(first, second, 1.5, 0.25)
        covered += low <= rate <= high
    assert covered / 10_000 == pytest.approx(0.95, abs=0.01)


def test_equal_means_and_variances_leave_different_tails():
    stats = {name: moments(p) for name, p in POPULATIONS.items()}
    assert [mean for mean, _ in stats.values()] == pytest.approx([1, 1, 1])
    assert stats["wide"][1] == pytest.approx(stats["mixture"][1])
    assert tail(POPULATIONS["narrow"], 2) < 1e-6
    assert tail(POPULATIONS["mixture"], 2) > 1.7 * tail(POPULATIONS["wide"], 2)


def test_posterior_matches_numerical_integration():
    population, observed, error = POPULATIONS["mixture"], 1.7, 0.4
    grid = [-3 + i / 1000 for i in range(9001)]
    density = [
        sum(w * NormalDist(m, s).pdf(x) for w, m, s in population)
        * NormalDist(x, error).pdf(observed)
        for x in grid
    ]
    expected = sum(d for x, d in zip(grid, density, strict=True) if x > 2) / sum(density)
    assert tail(posterior(population, observed, error), 2) == pytest.approx(expected, abs=0.001)


def test_only_the_matching_population_is_calibrated():
    truth = POPULATIONS["mixture"]
    predicted, actual = calibrate(truth, truth, 0.7, 2)
    assert predicted == pytest.approx(actual, abs=0.01)
    predicted, actual = calibrate(truth, POPULATIONS["narrow"], 0.7, 2)
    assert predicted < 0.01 < 0.09 < actual


def test_one_gap_cannot_separate_noise_from_heterogeneity():
    def spread(sd, noise, gap):
        return sqrt(sd**2 + rate_error(noise, gap) ** 2)

    assert spread(0.6, sqrt(0.14), 1) == pytest.approx(0.8)
    assert spread(sqrt(0.5), sqrt(0.07), 1) == pytest.approx(0.8)
    assert spread(0.6, sqrt(0.14), 2) != pytest.approx(spread(sqrt(0.5), sqrt(0.07), 2))
