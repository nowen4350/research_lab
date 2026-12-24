"""Score the chronological holdout, conditional on the precommitted prediction lock."""

import argparse
import hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from ct_sources import HERE, digest, read, require
from daily_inputs import AREAS, JOB_SOURCE, encode, inputs
from daily_predict import (
    BATTERY,
    ONE,
    PENALTY,
    RANK,
    RATES,
    choose,
    lock,
    predict,
    profiles,
    replay,
    scale,
)

RULES = ("averaged", "replayed", "constant")
TRIALS = {
    "main": (0, (1, 1), (1, 1)),
    "rotate1": (1, (1, 1), (1, 1)),
    "rotate2": (2, (1, 1), (1, 1)),
    "rotate3": (3, (1, 1), (1, 1)),
    "work50": (0, (1, 2), (1, 1)),
    "work150": (0, (3, 2), (1, 1)),
    "supply75": (0, (1, 1), (3, 4)),
    "supply125": (0, (1, 1), (5, 4)),
}


def physical(work, power, rate, store=BATTERY):
    """Separate charge, service and spill implementation."""
    pending = charge = peak = used = waste = 0
    for jobs, supply in zip(work, power, strict=True):
        service = min(charge + supply, rate, pending + jobs)
        used += service
        pending += jobs - service
        available = charge + supply - service
        spill = max(0, available - store)
        charge = available - spill
        waste += spill
        require(
            0 <= charge <= store and 0 <= service <= rate and min(pending, spill) >= 0,
            "physical state",
        )
        peak = max(peak, pending)
    require(used + pending == sum(work) and used + waste + charge == sum(power), "conservation")
    return pending, peak


def compare(work, power, forecast):
    realized = [replay(work, power, p) for p in RATES]
    require(realized == [physical(work, power, p) for p in RATES], "physical replay differs")
    actual, peak = realized[RANK]
    costs = [v + PENALTY * (p - ONE) for (v, _), p in zip(realized, RATES, strict=True)]
    best = min(costs)
    rules = {}
    for method in RULES:
        options = forecast[method]
        total, n, p90 = options[RANK]
        estimate = F(total, n * ONE)
        error = estimate - F(actual, ONE)
        gap = F(peak, ONE) - F(p90, n * ONE)
        pick = choose(options)
        tally = [v + PENALTY * (p - ONE) * m for (v, m, _), p in zip(options, RATES, strict=True)]
        require(tally[pick] == min(tally), "decision")
        rules[method] = dict(
            prediction=estimate,
            error=error,
            squared=error**2,
            pinball=max(9 * gap, -gap) / 10,
            regret=F(costs[pick] - best, ONE),
            pick=pick,
            tie=int(tally.count(tally[pick]) > 1),
        )
    return dict(
        actual=actual,
        peak=peak,
        oracle=costs.index(best),
        oracle_tie=costs.count(best) > 1,
        work=sum(work),
        supply=sum(power),
        rules=rules,
    )


def mean(v):
    return round(float(sum(v, F(0)) / len(v)), 6)


def picks(values):
    return [values.count(i) for i in range(len(RATES))]


def metrics(rows, details=False):
    result = {}
    for method in RULES:
        chunk = [row["rules"][method] for row in rows]
        result[method] = dict(mse=mean([v["squared"] for v in chunk]))
        if details:
            result[method].update(
                bias=mean([v["error"] for v in chunk]),
                average_prediction=mean([v["prediction"] for v in chunk]),
                p90_loss=mean([v["pinball"] for v in chunk]),
                regret=mean([v["regret"] for v in chunk]),
                choices=picks([v["pick"] for v in chunk]),
                ties=sum(v["tie"] for v in chunk),
                optimal=sum(v["regret"] == 0 for v in chunk),
            )
    return result


def pool(data):
    return dict(
        days=len(data),
        **{k: mean([F(r[k], ONE) for r in data]) for k in ("work", "supply", "actual", "peak")},
        no_miss=sum(r["actual"] == 0 for r in data),
        oracle=picks([r["oracle"] for r in data]),
        oracle_ties=sum(r["oracle_tie"] for r in data),
        loss=metrics(data, True),
    )


def score(train, test):
    require(lock(train) == read(HERE / "daily-lock.json"), "prediction lock")
    require(test["part"] == "test", "expected held-out period")
    fit = predict(train)
    jobs, g = profiles(test, fit["normalization"])
    require(len(jobs) == 28 and all(len(v) == 28 for v in g.values()), "test size")
    out = {"jobs": {}, "grid": {}, "sensitivity": {}}
    for part in (train, test):
        j = part["jobs"]
        require(j["rows_in_file"] == 117325, "public task count")
        out["jobs"][part["part"]] = dict(counts=j["counts"], seconds=sum(j["seconds"]))
        out["grid"][part["part"]] = part["power"]["counts"]
    for trial, (offset, js, gs) in TRIALS.items():
        rows = []
        for area in AREAS:
            for day in range(28):
                work = [scale(x, js) for x in jobs[day]]
                power = [scale(x, gs) for x in g[area][(day + offset * 7) % 28]]
                row = compare(work, power, fit["areas"][area][day % 7])
                rows.append(dict(row, area=area, week=day // 7))
        if trial == "main":
            out["primary"] = pool(rows)
            out["areas"] = {k: metrics([r for r in rows if r["area"] == k]) for k in AREAS}
            out["weeks"] = [metrics([r for r in rows if r["week"] == w]) for w in range(4)]
            out["paired"] = dict(
                Counter(
                    "replayed"
                    if v["rules"]["replayed"]["squared"] < v["rules"]["averaged"]["squared"]
                    else "averaged"
                    if v["rules"]["replayed"]["squared"] > v["rules"]["averaged"]["squared"]
                    else "tie"
                    for v in rows
                )
            )
        else:
            out["sensitivity"][trial] = metrics(rows)
    return out


def verify(summary):
    root = summary["primary"]
    require(root["days"] == 140 and sum(root["oracle"]) == 140, "day count")
    require(sum(summary["paired"].values()) == 140, "paired cases")
    require(len(summary["weeks"]) == 4 and summary["areas"].keys() == set(AREAS), "panels")
    require(summary["sensitivity"].keys() == TRIALS.keys() - {"main"}, "sensitivity design")
    for name, reg in (("train", 52336), ("test", 19731)):
        require(summary["jobs"][name]["counts"]["used"] == reg, "job count")
    scores = root["loss"]
    for k in RULES:
        r = scores[k]
        require(sum(r["choices"]) == 140 and 0 <= r["optimal"] <= 140, "decisions")
        require(abs(r["average_prediction"] - root["actual"] - r["bias"]) < 0.000003, "mean error")
        require(r["mse"] >= r["bias"] ** 2 and r["p90_loss"] >= 0 and r["regret"] >= 0, "loss sign")
        for panel in (summary["weeks"], summary["areas"].values()):
            require(
                abs(mean([row[k]["mse"] for row in panel]) - r["mse"]) < 0.000002, "pooled error"
            )
    require(
        scores["constant"]["mse"] < scores["replayed"]["mse"] < scores["averaged"]["mse"], "ranking"
    )
    require(
        scores["averaged"]["regret"] < scores["replayed"]["regret"] < scores["constant"]["regret"],
        "regret ranking",
    )
    require(
        all(min(a, key=lambda k: a[k]["mse"]) == "constant" for a in summary["areas"].values()),
        "area ranking",
    )
    print(
        "140 area-days, four weeks, five areas, seven perturbations. Historical constant wins MSE"
    )


def verify_originals(source, grid, archive=None):
    require(JOB_SOURCE["bytes"] == 1055988361, "trace size")
    for part in ("train", "test"):
        doc = inputs(source, grid, part)
        target = read(HERE / "daily-files.json")["extracts"][part]
        data = encode(doc)
        require(
            len(data) == target["bytes"] and hashlib.sha256(data).hexdigest() == target["sha256"],
            f"{part} differs from original extraction",
        )
        if archive:
            require((archive / f"{part}.json").read_bytes() == data, "archived extract differs")
    print("Both periods reproduced using the job archive and four original EIA files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    parser.add_argument("--originals", nargs=2, type=Path, metavar=("TRACE", "EIA"))
    args = parser.parse_args()
    summary = read(HERE / "daily-results.json")
    verify(summary)
    if args.check:
        for part, record in read(HERE / "daily-files.json")["extracts"].items():
            path = args.check / f"{part}.json"
            require(
                digest(path) == record["sha256"] and path.stat().st_size == record["bytes"],
                "input digest",
            )
        observed = score(read(args.check / "train.json"), read(args.check / "test.json"))
        require(summary == observed, "held-out scores differ")
        print("420 forecasts and 4480 physical replays matched")
    if args.originals:
        verify_originals(*args.originals, args.check)


if __name__ == "__main__":
    main()
