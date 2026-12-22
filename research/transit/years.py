"""Lock and replay ten independent December schedules with the same 2013 rule."""

import argparse
import json
from statistics import mean

from flights import DESTINATIONS, HERE, ROOT
from switch_scores import OTHERS, observe
from switches import NAMES, prepare

YEARS = tuple(str(y) for y in range(2015, 2025))


def compare(scores):
    if set(scores) != set(YEARS):
        raise ValueError("Need all ten years")
    output = {}
    for omit in ("none", *sorted(DESTINATIONS)):
        output[omit] = {}
        for other in OTHERS:
            rows = {y: scores[y]["advantage_per_100_by_omission"][omit][other] for y in YEARS}
            point, low, high = zip(*rows.values(), strict=True)
            output[omit][other] = {
                "mean": round(mean(point), 6),
                "wins": sum(v > 0 for v in point),
                "range": [min(point), max(point)],
                "low_mean": round(mean(low), 6),
                "low_wins": sum(v > 0 for v in low),
                "high_mean": round(mean(high), 6),
                "without_2020": round(mean(t[0] for y, t in rows.items() if y != "2020"), 6),
                "wins_without_2020": sum(t[0] > 0 and y != "2020" for y, t in rows.items()),
            }
    return output


def report(scores):
    contrasts = compare(scores)
    annual = {}
    for y, score in scores.items():
        table = score["advantage_per_100_by_omission"]
        annual[y] = dict(
            n=table["none"]["n"],
            missing=score["no_signal"] + score["signal_without_label"],
            vs_original=table["none"]["value"],
            without_boston=table["BOS"]["value"][0],
            vs_near=table["none"]["near"][0],
            vs_random=table["none"]["random"][0],
            vs_schedule=table["none"]["schedule"][0],
        )
    return {
        "years": annual,
        "sign_changes": sum(a["vs_original"][0] * a["without_boston"] < 0 for a in annual.values()),
        "observed": {
            k: int(sum(s["actual"]["calibrated"][k] for s in scores.values())) for k in NAMES
        },
        "expected": {
            k: round(sum(s["expected_on_calibrated"]["direction"][k] for s in scores.values()), 2)
            for k in NAMES
        },
        "comparisons": contrasts,
    }


def run(root, *, freeze=False, download=False):
    manifest = json.loads((HERE / "years-lock.json").read_bytes())
    if set(manifest) != set(YEARS):
        raise ValueError("Year coverage changed")
    predictions = {}
    locks = {}
    for y in YEARS:
        predictions[y], locks[y] = prepare(root, download, year=int(y), sha=manifest[y]["archive"])
    if freeze:
        return locks
    if manifest != locks:
        raise ValueError("Frozen predictions changed")
    return report({y: observe(root / "years" / y, predictions[y], locks[y]) for y in YEARS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--download", action="store_true")
    print(json.dumps(run(ROOT, **vars(parser.parse_args())), indent=2))
