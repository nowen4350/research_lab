"""Forecast daily unfinished work from training weeks only."""

import argparse
import hashlib
from itertools import product
from pathlib import Path

from ct_sources import HERE, read, require
from daily_inputs import AREAS, WEEKS, YEARS, encode
from job_queue import step

ONE = 1_000_000
BATTERY = 4 * ONE
RATES = (ONE, 1_250_000, 1_500_000, 2 * ONE)
RANK = RATES.index(1_250_000)
PENALTY = 6


def days(v):
    require(len(v) > 0 and len(v) % 24 == 0, "expected complete days")
    return [v[i : i + 24] for i in range(0, len(v), 24)]


def normalize(train):
    require(train["part"] == "train", "fit on training data only")
    loads = train["jobs"]["seconds"]
    plants = train["power"]["series"]
    require(len(loads) == 168 * WEEKS["train"] and sum(loads) > 0, "work hours")
    result = {"jobs": [ONE * len(loads), sum(loads)], "power": {}}
    for k in AREAS:
        rows = plants[k]
        require(len(rows) == 4 * 168 * len(YEARS["train"]), "supply weeks")
        totals = list(map(sum, zip(*rows, strict=True)))
        require(len(totals) == 2 and min(totals) > 0, "missing resource")
        result["power"][k] = [[550_000 * len(rows), v] for v in totals]
    return result


def scale(x, ratio):
    a, b = ratio
    require(x >= 0 and a > 0 and b > 0, "invalid scaling")
    return (2 * x * a + b) // (2 * b)


def profiles(data, ratios):
    workload = days([scale(x, ratios["jobs"]) for x in data["jobs"]["seconds"]])
    resources = {}
    for k in AREAS:
        w, s = ratios["power"][k]
        resources[k] = days([scale(a, w) + scale(b, s) for a, b in data["power"]["series"][k]])
    return workload, resources


def replay(a, g, rate, store=BATTERY):
    require(len(a) == len(g) == 24, "one day required")
    x = (0, store)
    peak = 0
    for jobs, power in zip(a, g, strict=True):
        x = step(x, jobs, power, store, rate)
        peak = max(peak, x[0])
    return x[0], peak


def summarize(outcomes):
    """Sum of terminal backlog, number of days and nearest-rank p90 of daily peaks."""
    n = len(outcomes)
    require(n > 0, "empty distribution")
    return [sum(v for v, _ in outcomes), n, sorted(p for _, p in outcomes)[(9 * n - 1) // 10]]


def averaged(a, g, p):
    """Multiply by both group sizes so the mean profile is evaluated exactly."""
    n = len(a) * len(g)
    work = [sum(col) * len(g) for col in zip(*a, strict=True)]
    supply = [sum(col) * len(a) for col in zip(*g, strict=True)]
    end, high = replay(work, supply, p * n, BATTERY * n)
    return [end, n, high]


def predict(train):
    scaling = normalize(train)
    jobs, supply = profiles(train, scaling)
    rows = {}
    for area, energy in supply.items():
        by_weekday = []
        all_days = [[] for _ in RATES]
        for weekday in range(7):
            a = jobs[weekday::7]
            g = energy[weekday::7]
            require(len(a) == 11 and len(g) == 12, "expected 11 × 12 days")
            table = {"averaged": [], "replayed": []}
            for i, p in enumerate(RATES):
                scenarios = [replay(work, power, p) for work, power in product(a, g)]
                all_days[i].extend(scenarios)
                m = averaged(a, g, p)
                r = summarize(scenarios)
                require(m[1] == r[1] and m[0] <= r[0], "training inequality")
                # All three predictions share one scale for this area, weekday and rate.
                table["averaged"].append([m[0], m[1], m[2]])
                table["replayed"].append([r[0], r[1], r[2] * r[1]])
            by_weekday.append(table)
        const = []
        for outcomes in all_days:
            s, n, q = summarize(outcomes)
            const.append([s, n, q * n])
        for table in by_weekday:
            table["constant"] = const
        rows[area] = by_weekday
    return {
        "normalization": scaling,
        "areas": rows,
        "rates": RATES,
        "storage": BATTERY,
        "penalty": PENALTY,
        "primary_rate": RATES[RANK],
    }


def choose(rows):
    require(len(rows) == len(RATES), "missing rate")
    # All candidates within one rule must have the same denominator.
    require(len({r[1] for r in rows}) == 1, "mixed scales")
    return min(range(len(rows)), key=lambda i: rows[i][0] + PENALTY * (RATES[i] - ONE) * rows[i][1])


def lock(training):
    output = predict(training)
    return {
        "training_sha256": hashlib.sha256(encode(training)).hexdigest(),
        "prediction_sha256": hashlib.sha256(encode(output)).hexdigest(),
        "areas": list(AREAS),
        "weekdays": 7,
        "training_pairs_per_cell": 132,
        "rates": list(RATES),
        "store": BATTERY,
        "primary": RATES[RANK],
        "penalty": PENALTY,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train", type=Path)
    args = parser.parse_args()
    outcome = lock(read(args.train))
    require(outcome == read(HERE / "daily-lock.json"), "changed forecast")
    print("420 area, weekday, rate and method combinations reproduce the lock")
