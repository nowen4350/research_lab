"""Replay the disjoint product comparison and audit same-origin returns."""

import argparse
import json
from collections import Counter
from pathlib import Path

from trade_signal import RESULTS as FIRST
from trade_signal import compare
from trade_signal_data import CN, HERE, sha
from trade_signal_diagnostics import differences
from trade_signal_events import event
from trade_signal_fit import BASE, YEARS
from trade_signal_score import advantage, brier, gather, ranks, rounded, sensitivity
from trade_signal_transfer import FILES, LOCK, counterflows, freeze, menus

RESULTS = HERE / "trade_signal_transfer_results.json"
RULES = BASE + ("turnover", "recent", "mechanical")


def measure(rows, task):
    models = list(rows[0].p)
    errors = brier(rows, models)
    means = errors.mean(axis=0)
    focus = "redirection" if task == "full" else "supply"
    i = models.index(focus)
    names = {"full": RULES, "loss": BASE, "later": BASE + ("status",)}[task]
    baseline = [models.index(k) for k in names]
    result = {
        "n": len(rows),
        "positive": sum(r.y for r in rows),
        "best": models[min(baseline, key=lambda idx: means[idx])],
        "brier": {k: rounded(v) for k, v in zip(models, means, strict=True)},
        focus: sensitivity(rows, errors, i, baseline),
        "chapters": len({r.hs[:2] for r in rows}),
    }
    if task == "full":
        yearly = {}
        for t in YEARS:
            current = [r for r in rows if r.year == t]
            error = brier(current, models).mean(axis=0)
            yearly[str(t)] = {
                "n": len(current),
                "positive": sum(r.y for r in current),
                "gain": rounded(advantage(error, i, baseline)),
            }
        result.update(
            years=yearly,
            wins=sum(cell["gain"] > 0 for cell in yearly.values()),
            versus_turnover=sensitivity(rows, errors, i, [models.index("turnover")]),
            supply=sensitivity(rows, errors, models.index("supply"), baseline),
            rank=ranks(rows, ("local", "supply", "turnover", "redirection")),
        )
    return result


def debit(old, base, end):
    """For each eligible credit check same origin and contemporaneous external decline."""
    first = counterflows(old, base)
    second = counterflows(base, end)
    declines = sum(min(d, 0) for _, d, _, _ in differences(base, end))
    matched = sum(pair[1] for pair in second.values())
    reverse = sum(min(q[0], second.get(i, (0, 0))[1]) for i, q in first.items())
    if not reverse <= matched <= end.kg - base.kg - declines:
        raise ValueError("Origin credits exceed gross changes")
    return sum(q[0] for q in first.values()), matched + declines, reverse + declines


def physical(data, predictions, group):
    counts = Counter()
    for t in YEARS:
        for r, _ in predictions[t][group]["full"]:
            end = data[t].get(r.hs)
            outcome = event(r.base, end)
            if outcome.covers() is None:
                continue
            first, matched, reverse = debit(data[t - 2].get(r.hs), r.base, end)
            material = first * 10 >= 3 * r.base.us.kg
            counts["losses"] += 1
            counts["prior_at_least_30pct_us"] += int(material)
            counts["prior_and_full"] += int(material and outcome.covers())
            counts["full"] += int(outcome.covers())
            counts["also_down_elsewhere"] += int(matched >= outcome.fall)
            counts["also_reverse"] += int(reverse >= outcome.fall)
    return dict(counts)


def evaluate(root):
    data = menus(root, 2024)
    stamp, predictions = freeze(data)
    if stamp != json.loads(LOCK.read_text()):
        raise ValueError("Expanded prediction digest")
    result = {}
    for group, panel in data.items():
        result[group] = {
            task: measure(gather(data, predictions, group, task), task)
            for task in ("loss", "full", "later")
        }
        result[group]["physical"] = physical(panel, predictions, group)
    r = result["extra"]["full"]
    result["pass"] = (
        r["redirection"]["gain"] >= 0.002 and r["redirection"]["resample"][0] > 0 and r["wins"] >= 2
    )
    return result


def check(result):
    stamp = json.loads(LOCK.read_text())
    if stamp["files"] != {f: sha(HERE / f) for f in FILES} or not stamp["mechanical_draws"]:
        raise ValueError("Changed transfer model")
    for task, r in json.loads(FIRST.read_text())[str(CN)].items():
        if task in ("loss", "full", "later"):
            s = result["original"][task]
            if (
                r["n"] != s["n"]
                or r["positive"] != s["positive"]
                or not r["brier"].items() <= s["brier"].items()
            ):
                raise ValueError("Original sample changed")
    for group in ("extra", "original"):
        r, p = result[group]["full"], result[group]["physical"]
        if not (
            r["n"] == p["losses"] == sum(cell["n"] for cell in r["years"].values())
            and 0
            <= p["also_reverse"]
            <= p["also_down_elsewhere"]
            <= p["full"]
            == r["positive"]
            < r["n"]
            and r["positive"] > 0
            and r["rank"]["pairs"] > 0
        ):
            raise ValueError("Mismatched expanded sample")
        total = sum(v[group]["probabilities"] for v in stamp["years"].values())
        print(
            group,
            total,
            "locked probabilities",
            r["positive"],
            "/",
            r["n"],
            r["best"],
            r["redirection"],
        )
    print("Transfer pass", result["pass"])


def run(root=None, draft=False):
    if draft and not root:
        raise ValueError("No inputs")
    result = evaluate(root) if root else json.loads(RESULTS.read_text())
    check(result)
    compare(RESULTS, result, draft)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Read-only tariff-test/v1 directory")
    parser.add_argument("--draft", action="store_true", help="Write aggregates privately")
    args = parser.parse_args()
    run(args.root, args.draft)
