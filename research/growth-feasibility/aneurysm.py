"""Which earlier scan helps predict a later one? Fit, freeze predictions, then score."""

import argparse
import hashlib
import json
import random
from collections import defaultdict
from math import log, pi, sqrt
from pathlib import Path
from statistics import NormalDist, fmean, median, variance

from aneurysm_data import held_out, load

HERE = Path(__file__).parent
LOCK = HERE / "aneurysm-lock.json"
FLOOR, CUTOFF, LARGE = 30, 45, 40
NEAR, FAR, HORIZON = 0.3, 0.75, (0.75, 2.5)
MODELS = {  # which of error SD, mean rate, rate SD and wander SD are free
    "error only": (0,),
    "common rate": (0, 1),
    "varied rate": (0, 1, 2),
    "varied rate and wander": (0, 1, 2, 3),
}
LOSS_RATIOS = (1, 4, 9)  # cost of a miss relative to a false flag


def episode(scans):
    """Measured sizes from the first at or above FLOOR up to the first coded value."""
    kept = []
    for age, size in scans:
        if (age, size) == (60.0, 29.0):  # one constructed entry row per person
            continue
        if not kept and size < FLOOR:
            continue
        if size in (0, 29):  # missing, and "normal" recorded without a size
            break
        kept.append((age, size))
    return kept


def follow(scans, params):
    """Filter size and rate through the scans. Return the final state and log score."""
    error, mean, spread, wander = params
    size, rate, a, b, c = 40.0, mean, 900.0, 0.0, spread**2
    score, last = 0.0, scans[0][0]
    for index, (age, seen) in enumerate(scans):
        gap, last = age - last, age
        size += rate * gap
        a += 2 * gap * b + gap * gap * c + wander**2 * gap
        b += gap * c
        total, miss = a + error**2, seen - size
        if index:
            score -= (log(2 * pi * total) + miss * miss / total) / 2
        size, rate = size + a / total * miss, rate + b / total * miss
        a, b, c = a - a * a / total, b - a * b / total, c - b * b / total
    return (size, rate, a, b, c), score


def predict(scans, params, age):
    """Mean and SD of the reading at a later age."""
    (size, rate, a, b, c), _ = follow(scans, params)
    gap = age - scans[-1][0]
    spread = a + 2 * gap * b + gap * gap * c + params[3] ** 2 * gap + params[0] ** 2
    return size + rate * gap, sqrt(spread)


def fit(episodes, free):
    """Maximum likelihood by a shrinking pattern search. The first scan is conditioned on."""
    params = [3.0, 0.0, 0.0, 0.0]
    for index in free[1:]:
        params[index] = 1.0
    best, step = sum(follow(e, params)[1] for e in episodes), 1.0
    while step > 1e-3:
        moved = False
        for index in free:
            for sign in (1, -1):
                trial = list(params)
                trial[index] += sign * step
                if index != 1 and trial[index] < (0.1 if index == 0 else 0):
                    continue
                score = sum(follow(e, trial)[1] for e in episodes)
                if score > best:
                    params, best, moved = trial, score, True
        if not moved:
            step /= 2
    return [round(p, 4) for p in params], round(best, 3)


def landmarks(scans):
    """Pair each latest scan with a target, and with a near and a far earlier scan."""
    for index, (age, _) in enumerate(scans):
        later = [s for s in scans[index + 1 :] if HORIZON[0] <= s[0] - age <= HORIZON[1]]
        near = [s for s in scans[:index] if 0 < age - s[0] < NEAR]
        far = [s for s in scans[:index] if age - s[0] >= FAR]
        yield index, later[0] if later else None, near[-1:], far[-1:]


def split(people, test):
    rows = {p: episode(s) for p, s in people.items() if held_out(p) == test}
    return {p: s for p, s in rows.items() if s}


def near_repeat(episodes):
    """Error SD from scans under NEAR years apart. Growth between them is ignored."""
    gaps = [
        y[1] - x[1]
        for scans in episodes
        for x, y in zip(scans, scans[1:])
        if 0 < y[0] - x[0] < NEAR
    ]
    middle = median(gaps)
    robust = 1.4826 * median(abs(g - middle) for g in gaps) / sqrt(2)
    return {
        "pairs": len(gaps),
        "error_sd": round(sqrt(variance(gaps) / 2), 3),
        "robust_sd": round(robust, 3),
        "changes_of_10_or_more": sum(abs(g) >= 10 for g in gaps),
    }


def fits(people):
    episodes = [s for s in split(people, False).values() if len(s) > 1]
    small = [s for s in episodes if s[0][1] < LARGE]
    out = {}
    for name, free in MODELS.items():
        params, score = fit(episodes, free)
        out[name] = {"params": params, "log_likelihood": score}
    params, score = fit(small, MODELS["varied rate"])
    out["small only"] = {"params": params, "log_likelihood": score}
    return {
        "participants": len(episodes),
        "small_participants": len(small),
        "near_repeat": near_repeat(episodes),
        "models": out,
    }


def predictions(people, models, test=True):
    """Predict each target reading. The target's size is never read here."""
    rows = []
    varied = models["varied rate"]["params"]
    for person, scans in sorted(split(people, test).items()):
        for index, target, near, far in landmarks(scans):
            if target is None:
                continue
            history, latest, age = scans[: index + 1], scans[index], target[0]
            made = {k: predict(history, v["params"], age) for k, v in models.items()}
            made["latest"] = predict([latest], varied, age)
            if near and far:
                made["add near"] = predict([*near, latest], varied, age)
                made["add far"] = predict([*far, latest], varied, age)
                made["add both"] = predict([*far, *near, latest], varied, age)
            rows.append(
                {
                    "person": person,
                    "index": index,
                    "target_age": age,
                    "large": scans[0][1] >= LARGE,
                    "made": {k: [round(x, 6) for x in v] for k, v in made.items()},
                }
            )
    return rows


def digest(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def by_person(rows, value):
    groups = defaultdict(list)
    for row in rows:
        groups[row["person"]].append(value(row))
    return [fmean(v) for v in groups.values()]


def interval(values, seed=0, draws=4000):
    """Percentile bootstrap over participants, who count equally."""
    rng = random.Random(seed)
    means = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(draws))
    return [round(v, 3) for v in (fmean(values), means[draws // 40], means[-draws // 40])]


def log_score(row, name):
    mean, sd = row["made"][name]
    return -log(sd * sqrt(2 * pi)) - ((row["seen"] - mean) / sd) ** 2 / 2


def measures(rows, name):
    unit, z90 = NormalDist(), NormalDist().inv_cdf(0.95)

    def above(row):
        mean, sd = row["made"][name]
        return unit.cdf((mean - CUTOFF) / sd)

    def average(value):
        return round(fmean(by_person(rows, value)), 3)

    out = {
        "log_score": average(lambda r: log_score(r, name)),
        "absolute_error": average(lambda r: abs(r["seen"] - r["made"][name][0])),
        "coverage_90": interval(
            by_person(
                rows, lambda r: abs(r["seen"] - r["made"][name][0]) <= z90 * r["made"][name][1]
            )
        ),
        "predicted_above": average(above),
        "observed_above": average(lambda r: r["seen"] >= CUTOFF),
        "brier": average(lambda r: (above(r) - (r["seen"] >= CUTOFF)) ** 2),
    }
    for ratio in LOSS_RATIOS:

        def loss(row, flag, ratio=ratio):
            event = row["seen"] >= CUTOFF
            return ratio * (event and not flag) + (flag and not event)

        out[f"loss_{ratio}"] = {
            "model": average(lambda r: loss(r, above(r) * ratio > 1 - above(r))),
            "flag all": average(lambda r: loss(r, True)),
            "flag none": average(lambda r: loss(r, False)),
        }
    return out


def score(people, rows, test=True):
    groups = split(people, test)
    rows = [
        r | {"seen": dict(groups[r["person"]][r["index"] + 1 :])[r["target_age"]]}
        for r in rows
    ]
    both = [r for r in rows if "add near" in r["made"]]
    large = [r for r in rows if r["large"]]

    def cell(part, names):
        if not part:
            return {"participants": 0, "targets": 0}
        return {
            "participants": len({r["person"] for r in part}),
            "targets": len(part),
            "scores": {n: measures(part, n) for n in names},
        }

    def gain(part, better, worse):
        return interval(
            by_person(part, lambda r: log_score(r, better) - log_score(r, worse))
        )

    missing = {"below cutoff": [0, 0], "at or above cutoff": [0, 0]}
    for scans in groups.values():
        for index, target, _, _ in landmarks(scans):
            tally = missing["at or above cutoff" if scans[index][1] >= CUTOFF else "below cutoff"]
            tally[0] += target is None
            tally[1] += 1
    extra = ("latest", "add near", "add far", "add both")
    return {
        "same_target": cell(both, extra),
        "gain": {
            f"{a} over {b}": gain(both, a, b)
            for a, b in (
                ("add far", "add near"),
                ("add near", "latest"),
                ("add far", "latest"),
            )
            if both
        },
        "all_targets": cell(rows, ("latest", *MODELS)),
        "varied rate over error only (added after scoring)": gain(
            rows, "varied rate", "error only"
        ),
        "shift_to_large": cell(large, ("varied rate", "small only")),
        "scans_without_target": missing,
    }


def planned(params, near=0.25, far=1.0, horizon=1.0):
    """Model-only SDs of the true rate after one extra scan. A same-day repeat has gap 0."""
    cases = {"latest": [], "same-day repeat": [0.0], "near": [near], "far": [far]}
    out = {}
    for name, gaps in cases.items():
        scans = [(-g, 40.0) for g in gaps] + [(0.0, 40.0)]
        state, _ = follow(scans, params)
        out[name] = {
            "rate_sd": round(sqrt(state[4]), 3),
            "reading_sd": round(predict(scans, params, horizon)[1], 3),
        }
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("develop", "freeze", "score"))
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    people = load(args.package)
    if args.step == "score":
        lock = json.loads(LOCK.read_text())
        rows = predictions(people, lock["fit"]["models"])
        if digest(rows) != lock["predictions_sha256"]:
            raise SystemExit("predictions differ from the frozen digest")
        out = score(people, rows)
        out["held_out_near_repeat"] = near_repeat(split(people, True).values())
        out["planned"] = planned(lock["fit"]["models"]["varied rate"]["params"])
    else:
        out = {"fit": fits(people)}
        test = args.step == "freeze"
        rows = predictions(people, out["fit"]["models"], test)
        out |= {"targets": len(rows), "predictions_sha256": digest(rows)}
        if not test:
            out["development"] = score(people, rows, False)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
