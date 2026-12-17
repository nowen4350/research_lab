"""Two related gastric cancer questions. Predict a held-out log HR, never a treatment."""

import argparse
import csv
import json
from dataclasses import dataclass
from math import exp, log, pi, sqrt
from pathlib import Path
from statistics import NormalDist

MODES = ("independent", "common", "separate", "partial", "exchangeable")


@dataclass(frozen=True)
class Estimate:
    pmid: int
    group: int
    y: float
    se: float


def studies():
    rows = []
    with Path(__file__).with_name("effects.csv").open() as file:
        for r in csv.DictReader(file):
            lo, hr, hi = (float(r[k]) for k in ("lower", "hr", "upper"))
            if not (0 < lo < hr < hi):
                raise ValueError("Check the printed interval")
            sign = -1 if int(r["reverse"]) else 1
            group = ("post_resection", "prevention").index(r["population"])
            rows.append(Estimate(int(r["pmid"]), group, sign * log(hr), log(hi / lo) / 3.92))
    if len({s.pmid for s in rows}) != len(rows):
        raise ValueError("Duplicate paper")
    return rows


def component(rows, target, rho, sigma, tau):
    """Analytic normal update for two correlated group means at a fixed heterogeneity."""
    s, t = [0.0, 0.0], [0.0, 0.0]
    residual = 0.0
    for row in rows:
        v = row.se**2 + tau**2
        s[row.group] += 1 / v
        t[row.group] += row.y / v
        residual += log(2 * pi * v) + row.y**2 / v
    a, b = sigma**2, rho * sigma**2
    # C = (I + V diag(s))^-1 V is well-defined even for a common mean.
    det = (1 + a * s[0]) * (1 + a * s[1]) - b * b * s[0] * s[1]
    var = [(a + (a * a - b * b) * s[1 - g]) / det for g in range(2)]
    means = [var[g] * t[g] + b / det * t[1 - g] for g in range(2)]
    marginal = -0.5 * (residual + log(det) - sum(x * y for x, y in zip(t, means, strict=True)))
    g = target.group
    return marginal, NormalDist(means[g], sqrt(var[g] + tau**2 + target.se**2))


def predictive(rows, target, mode, scale=0.35, sigma=0.7, steps=240):
    """Predict a future published log HR including its assumed sampling variance."""
    if any(r.pmid == target.pmid for r in rows):
        raise ValueError("The target is in the training set")
    if mode not in MODES or sigma <= 0 or scale <= 0 or steps < 1:
        raise ValueError("Invalid model settings")
    rho = 0.5 if mode == "partial" else 1.0
    if mode == "independent":
        return [(1.0, NormalDist(0, sqrt(sigma**2 + target.se**2)))]
    if mode == "separate":
        rows = [r for r in rows if r.group == target.group]
    if mode == "common":
        return [(1.0, component(rows, target, 1, sigma, 0)[1])]
    # Midpoint quadrature over a half-normal prior, to six scale parameters.
    components = []
    for j in range(steps):
        tau = (j + 0.5) * 6 * scale / steps
        marginal, dist = component(rows, target, rho, sigma, tau)
        components.append((marginal - 0.5 * (tau / scale) ** 2, dist))
    shift = max(w for w, _ in components)
    norm = sum(exp(w - shift) for w, _ in components)
    return [(exp(w - shift) / norm, d) for w, d in components]


def quantile(mixture, p):
    lo, hi = -12.0, 12.0
    for _ in range(56):
        mid = (lo + hi) / 2
        if sum(w * d.cdf(mid) for w, d in mixture) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def score(rows, scale=0.35, sigma=0.7, steps=240):
    """Leave one report out. Larger log predictive density is better."""
    result = {}
    for mode in MODES:
        folds = []
        for target in rows:
            other = [r for r in rows if r != target]
            mix = predictive(other, target, mode, scale, sigma, steps)
            log_score = log(sum(w * d.pdf(target.y) for w, d in mix))
            lower, median, upper = [exp(quantile(mix, p)) for p in (0.025, 0.5, 0.975)]
            folds.append(
                {
                    "pmid": target.pmid,
                    "log_score": log_score,
                    "observed": exp(target.y),
                    "predicted": median,
                    "lo": lower,
                    "hi": upper,
                    "covered": lower <= exp(target.y) <= upper,
                }
            )
        result[mode] = {
            "sum_log_score": sum(f["log_score"] for f in folds),
            "coverage": sum(f["covered"] for f in folds),
            "folds": folds,
        }
    return result


def run(folder):
    rows = studies()
    results = {}
    for name, cohort, options in [
        ("reference", rows, {}),
        ("less_heterogeneity", rows, {"scale": 0.15}),
        ("more_heterogeneity", rows, {"scale": 0.7}),
        ("wider_prior", rows, {"sigma": 1.4}),
        ("exclude_adjusted", [r for r in rows if r.pmid != 29800546], {}),
        ("exclude_cluster", [r for r in rows if r.pmid != 39079993], {}),
    ]:
        results[name] = score(cohort, **options)
        print(name, {key: round(v["sum_log_score"], 3) for key, v in results[name].items()})
    (folder / "borrowing.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
