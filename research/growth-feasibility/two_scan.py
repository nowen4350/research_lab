"""Synthetic growth rates from two noisy sizes. All units and parameters are invented."""

import argparse
import json
import random
from math import exp, fsum, hypot, isfinite, log, sqrt
from statistics import NormalDist

UNIT = NormalDist()
# (weight, mean, sd) of the true rate in doublings per time unit. Every mean is 1.
# "wide" and "mixture" also share a variance of 0.40.
POPULATIONS = {
    "narrow": ((1.0, 1.0, 0.2),),
    "wide": ((1.0, 1.0, sqrt(0.4)),),
    "mixture": ((0.9, 0.8, 0.2), (0.1, 2.8, 0.2)),
}


def positive(**values):
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")


def rate_error(noise, gap):
    """SD of the estimated rate when each log2 size has independent error SD `noise`."""
    positive(noise=noise, gap=gap)
    return sqrt(2) * noise / gap


def estimate(first, second, gap, noise, level=0.95):
    """Rate and error-only interval from two sizes. Uses no population assumption."""
    positive(first=first, second=second)
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    error = rate_error(noise, gap)
    rate = (log(second) - log(first)) / log(2) / gap
    margin = UNIT.inv_cdf((1 + level) / 2) * error
    return rate, rate - margin, rate + margin


def gap_needed(noise, half_width, level=0.95):
    """Shortest gap whose error-only interval has at most this half-width."""
    positive(half_width=half_width)
    return UNIT.inv_cdf((1 + level) / 2) * rate_error(noise, 1) / half_width


def moments(population):
    mean = fsum(w * m for w, m, _ in population)
    return mean, fsum(w * (s * s + (m - mean) ** 2) for w, m, s in population)


def tail(population, cutoff, error=0.0):
    """P(rate > cutoff), or P(estimated rate > cutoff) when error is positive."""
    return fsum(w * UNIT.cdf((m - cutoff) / hypot(s, error)) for w, m, s in population)


def posterior(population, rate, error):
    """Condition a normal mixture on one estimated rate with known error."""
    positive(error=error)
    logs = [
        log(w) - log(hypot(s, error)) - ((rate - m) / hypot(s, error)) ** 2 / 2
        for w, m, s in population
    ]
    peak = max(logs)
    weights = [exp(value - peak) for value in logs]
    total = fsum(weights)
    return tuple(
        (
            weight / total,
            (m * error**2 + rate * s**2) / (s**2 + error**2),
            s * error / hypot(s, error),
        )
        for weight, (_, m, s) in zip(weights, population, strict=True)
    )


def calibrate(truth, assumed, error, cutoff, count=20_000, seed=0):
    """Compare the mean predicted tail probability with its simulated frequency."""
    rng = random.Random(seed)
    predicted, exceeded = [], 0
    for _ in range(count):
        _, mean, sd = rng.choices(truth, [w for w, _, _ in truth])[0]
        rate = rng.gauss(mean, sd)
        exceeded += rate > cutoff
        predicted.append(tail(posterior(assumed, rng.gauss(rate, error), error), cutoff))
    return fsum(predicted) / count, exceeded / count


def report(noise=0.25, cutoff=2.0, observed=2.0, gaps=(0.5, 1.0, 2.0), seed=0):
    result = {
        "noise": noise,
        "cutoff": cutoff,
        "observed_rate": observed,
        "seed": seed,
        "gap_for_half_width_0.5": round(gap_needed(noise, 0.5), 3),
        "populations": {},
        "gaps": [],
    }
    for name, population in POPULATIONS.items():
        mean, variance = moments(population)
        result["populations"][name] = {
            "mean": round(mean, 4),
            "variance": round(variance, 4),
            "true_tail": round(tail(population, cutoff), 6),
        }
    for gap in gaps:
        error = rate_error(noise, gap)
        row = {"gap": gap, "interval": [], "populations": {}}
        row["interval"] = [round(x, 3) for x in estimate(1, 2 ** (observed * gap), gap, noise)[1:]]
        for name, population in POPULATIONS.items():
            predicted, actual = calibrate(
                POPULATIONS["mixture"], population, error, cutoff, seed=seed
            )
            row["populations"][name] = {
                "measured_tail": round(tail(population, cutoff, error), 4),
                "tail_given_observed": round(
                    tail(posterior(population, observed, error), cutoff), 4
                ),
                "mean_prediction_if_truth_is_mixture": round(predicted, 4),
                "simulated_frequency": round(actual, 4),
            }
        result["gaps"].append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--noise", type=float, default=0.25, help="error SD per log2 size")
    parser.add_argument("--cutoff", type=float, default=2.0)
    parser.add_argument(
        "--observed", type=float, default=2.0, help="estimated rate to condition on"
    )
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(report(args.noise, args.cutoff, args.observed, seed=args.seed), indent=2))


if __name__ == "__main__":
    main()
