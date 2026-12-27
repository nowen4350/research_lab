"""Score the two locked probability sets. Export only aggregates and deletion ranges."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import blends
from risk_rules import BANDS, BLOCKS, HERE, LEAD_END, MODELS, PRIMARY, TEST, decide, digest, plan

from data.evidence import read

TARGET = HERE / "pressure.json"


def avg(x):
    return math.fsum(x) / len(x) if x else None


def dec(x):
    return round(x, 10) if x is not None else None


def logloss(y, p):
    if not 0 < p < 1:
        raise ValueError("Probability must be interior")
    return -math.log(p) if y else -math.log1p(-p)


def evaluate(pairs, detail=False):
    if not pairs:
        raise ValueError("Empty score")
    stats = {
        "count": len(pairs),
        "positive": sum(y for y, p in pairs),
        "mean": dec(avg([p for y, p in pairs])),
        "log": dec(avg([logloss(y, p) for y, p in pairs])),
        "brier": dec(avg([(p - int(y)) ** 2 for y, p in pairs])),
    }
    if detail:
        bands = [[0, 0, 0.0] for _ in BANDS]
        for y, p in pairs:
            k = next(i for i, end in enumerate(BANDS) if p < end)
            bands[k][0] += 1
            bands[k][1] += int(y)
            bands[k][2] += p
        stats["calibration"] = [[n, a, dec(expected)] for n, a, expected in bands]
    return stats


def differences(subset, pred):
    out = {}
    for name in ("context", "pressure", "physical"):
        ps = [(y, pred[name, k]) for k, y in subset]
        out[name] = evaluate(ps)
    return out


def grouped(rows, fn):
    groups = defaultdict(list)
    for k, y in rows:
        groups[fn(k)].append((k, y))
    return groups


def change(rows, pred):
    return math.fsum(
        logloss(y, pred["context", k]) - logloss(y, pred["pressure", k]) for k, y in rows
    )


def drop_range(rows, pred, group):
    total = change(rows, pred)
    values = [
        (total - change(subset, pred)) / (len(rows) - len(subset))
        for subset in grouped(rows, group).values()
    ]
    return {
        "trials": len(values),
        "positive": sum(x > 0 for x in values),
        "range": [dec(min(values)), dec(max(values))],
    }


def measure(panel, predictions, split, target):
    actual = panel.events[target]
    rows = [(k, (k[1], k[2]) in actual) for k in sorted(panel.values) if k[2] in TEST]
    ps = {(name, k): p for (s, t, name, k), p in predictions.items() if s == split and t == target}
    common = [(k, y) for k, y in rows if k[2] <= LEAD_END]
    main = target == "main"
    stats = {
        "all": {
            model: evaluate([(y, ps[model, k]) for k, y in rows], main)
            for model in MODELS
            if model != "lead"
        }
    }
    if not main:
        return stats
    stats["matched"] = {
        name: evaluate([(y, ps[name, k]) for k, y in common])
        for name in ("pressure", "lead", "context")
    }
    stats["by_region"] = {
        q: differences(group, ps) for q, group in sorted(grouped(rows, lambda k: k[3]).items())
    }
    stats["by_year"] = {
        str(q): [len(group), sum(y for k, y in group), dec(change(group, ps) / len(group))]
        for q, group in sorted(grouped(rows, lambda k: k[2]).items())
    }
    stats["omit_region"] = drop_range(rows, ps, lambda k: k[3])
    stats["omit_country"] = drop_range(rows, ps, lambda k: k[0])

    # Earlier absence is known. A quiet immediately preceding year is a post-hoc subset.
    def quiet(k, delay):
        return not any((k[1], k[2] - a) in actual for a in (delay, delay + 1))

    groups = {
        "quiet_known": lambda k: quiet(k, 2),
        "quiet_actual": lambda k: quiet(k, 1),
        "recent": lambda k: not quiet(k, 2),
        "stable": lambda k: k[0] not in ("VNM", "YEM"),
        "without_big": lambda k: k[0] not in ("CHN", "USA"),
        "without_four": lambda k: k[0] not in ("VNM", "YEM", "CHN", "USA"),
        "producer": lambda k: panel.values[k]["mine"],
        "not_identified": lambda k: not panel.values[k]["mine"],
        "without_pair": lambda k: k[0] not in ("COD", "COG"),
    }
    stats["strata"] = {
        name: differences([(k, y) for k, y in rows if fn(k)], ps) for name, fn in groups.items()
    }
    moves = [ps["pressure", k] - ps["context", k] for k, y in rows]
    stats["movement"] = {
        "up": sum(v > 0 for v in moves),
        "down": sum(v < 0 for v in moves),
        "absolute_mean": dec(avg([abs(v) for v in moves])),
        "signed_mean": dec(avg(moves)),
    }
    return stats


def model_summary(coefs):
    terms = ("price", "china_gap", "usa_gap", "lead_price", "lead_gap")
    out = {}
    for name in ("prices", "pressure", "usa", "lead"):
        out[name] = {}
        for term in set(terms).intersection(MODELS[name]):
            values = [float(coefs["main", block, name][term]) for block in BLOCKS]
            out[name][term] = {
                "range": [dec(min(values)), dec(max(values))],
                "positive": sum(x > 0 for x in values),
            }
    return out


def scores(data):
    panel, pred, coefs, _ = data
    result = {
        split: {target: measure(panel, pred, split, target) for target in PRIMARY}
        for split in ("time_region", "time")
    }
    result["trained"] = model_summary(coefs)
    result["blends"] = blends.harvest(panel, pred)
    return result


def reporting(panel, output):
    counts = Counter()
    for (iso, _, year, _), numbers in panel.values.items():
        if year not in TEST:
            continue
        for stage in ("mine", "refinery"):
            key = year - 3, iso, stage
            q = output.get(key)
            state = (
                "absent"
                if key not in output
                else "unknown"
                if q is None
                else "nil"
                if q == 0
                else "positive"
            )
            if (state == "positive") != numbers[stage]:
                raise ValueError("Inconsistent reporting")
            counts[stage + "_" + state] += 1
    return dict(counts)


def collect(root):
    from repair import repaired
    from repair_predict import CORRECTION, fitted
    from risk_data import copper

    bundles, proof = fitted(root)
    if proof != read(CORRECTION):
        raise ValueError("Prediction locks changed")
    out = {k: scores(data) for k, data in bundles.items()}
    old = bundles["original"][0].audit["mine_coverage"]
    out["original"]["reporting"] = {k[5:]: v for k, v in old.items() if k.startswith("test_")}
    with repaired(root) as (temp, _):
        out["corrected"]["reporting"] = reporting(bundles["corrected"][0], copper(temp)[0])
    return out


def logs(d):
    return {k: v["log"] for k, v in d.items()}


def summarize(inp):
    transfer = inp["time_region"]["main"]
    time = inp["time"]["main"]
    a = transfer["all"]["pressure"]
    n, yes = a["count"], a["positive"]
    pairs = transfer["matched"]["lead"]["count"]
    blocks = {k: logs(v) for k, v in transfer["by_region"].items()}
    core = logs(transfer["all"])
    verdict = decide(n, yes, pairs, blocks, core, logs(time["all"]), logs(transfer["matched"]))
    if sum(v["pressure"]["count"] for v in transfer["by_region"].values()) != n:
        raise ValueError("Region totals")
    if sum(v[1] for v in transfer["by_year"].values()) != yes:
        raise ValueError("Year totals")
    for v in transfer["all"].values():
        if sum(b[0] for b in v["calibration"]) != n or sum(b[1] for b in v["calibration"]) != yes:
            raise ValueError("Calibration totals")
    return {
        "calls": verdict,
        "gain": dec(core["context"] - core["pressure"]),
        "gain_vs_physical": dec(core["physical"] - core["pressure"]),
        "equal_region_gain": dec(avg([x["context"] - x["pressure"] for x in blocks.values()])),
        "region_wins": sum(x["context"] > x["pressure"] for x in blocks.values()),
        "positive_years": sum(x[2] > 0 for x in transfer["by_year"].values()),
    }


def report(results):
    base = read(HERE / "risk-predictions.json")
    fix = read(HERE / "repair-predictions.json")
    if (
        base["plan"] != plan()["digest"]
        or fix["parent"] != base["lock_digest"]
        or fix["new"]["plan"] != base["plan"]
        or base["prediction_digest"] == fix["new"]["prediction_digest"]
    ):
        raise ValueError("Prediction chain changed")
    mix = {k: blends.bounds(d["blends"]) for k, d in results.items()}
    for name in results:
        if (
            results[name]["blends"]["n"]
            != results[name]["time_region"]["main"]["all"]["context"]["count"]
        ):
            raise ValueError("Blend coverage differs")
    return {
        "certificates": mix["corrected"].pop("certificates"),
        "mixed": mix,
        "raw_lock": base["lock_digest"],
        "correction_lock": fix["correction_lock"],
        "verdicts": {k: summarize(d) for k, d in results.items()},
        "digest": digest(results),
        "inputs": results,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    if args.write and not args.root:
        p.error("Raw inputs required for writing")
    vals = report(collect(args.root) if args.root else read(TARGET)["inputs"])
    if args.write:
        args.write.write_text(json.dumps(vals, indent=2, sort_keys=True) + "\n")
    elif vals != read(TARGET):
        raise ValueError("Scores changed")
    for k, summary in vals["verdicts"].items():
        print(k, summary)


if __name__ == "__main__":
    main()
