"""Replay the frozen benchmark from the repository root or check its public aggregates."""

import argparse
import json
from pathlib import Path

from trade_signal_data import CN, HERE, JP, PRIVATE
from trade_signal_diagnostics import challenge, validate_challenge
from trade_signal_fit import LOCKED, TASKS, YEARS, sha
from trade_signal_prior import FILE, tabulate
from trade_signal_score import evaluate, locked

RESULTS = HERE / "trade_signal_results.json"
CHECKS = HERE / "trade_signal_checks.json"


def encode(obj):
    return json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n"


def check(observed, prior):
    stamps = [json.loads((HERE / f"trade_signal_{t}.json").read_text()) for t in YEARS]
    for t, s in zip(YEARS, stamps, strict=True):
        if (
            (s["year"], s["as_of_trade_year"], s["trained_through"]) != (t, t - 1, 2021)
            or s["files"] != {k: sha(HERE / k) for k in LOCKED}
            or s["training"] != stamps[0]["training"]
        ):
            raise ValueError("Changed lock", t)
    for j in (CN, JP):
        for task in TASKS:
            r = observed[str(j)][task]
            if not (0 < r["positive"] < r["n"] and r["chapters"] > 1 and r["ranks"]["pairs"]):
                raise ValueError("Insufficient cases")
            for key in ("n", "positive"):
                if sum(v[key] for v in r["years"].values()) != r[key]:
                    raise ValueError("Annual mismatch")
            for t, stamp in zip(YEARS, stamps, strict=True):
                if r["years"][str(t)]["n"] > stamp["markets"][str(j)]["counts"][task]:
                    raise ValueError("Unexpected denominator")
            for key, value in r["brier"].items():
                avg = sum(v["brier"][key] * v["n"] for v in r["years"].values()) / r["n"]
                if abs(value - avg) > 1.1e-7:
                    raise ValueError("Score arithmetic")
    for task, (total, positives) in stamps[0]["training"].items():
        den, nums = {
            "loss": (["known_us"], ["loss"]),
            "later": (["retain_observed", "catch_up_observed"], ["retain", "catch_up"]),
        }.get(task, (["weighed_losses"], [task]))
        for fields, expected in ((den, total), (nums, positives)):
            n = sum(
                c[k]
                for year in ("2019", "2020", "2021")
                for c in prior[year].values()
                for k in fields
            )
            if n != expected:
                raise ValueError("Training counts changed", task)
    cases = sum(s["markets"][str(j)]["probabilities"] for s in stamps for j in (CN, JP))
    print(f"{len(stamps)} prediction locks, {cases:,} probabilities")
    for j in (CN, JP):
        for task in TASKS:
            r = observed[str(j)][task]
            print(j, task, r["positive"], "/", r["n"], r["best"], r["supply"])
    print("Primary pass", observed["primary_pass"])


def compare(path, obj, draft):
    value = encode(obj)
    if draft:
        PRIVATE.mkdir(exist_ok=True, parents=True)
        (PRIVATE / path.name).write_text(value)
    elif path.read_text() != value:
        raise ValueError("Aggregate replay mismatch", path.name)


def run(root=None, draft=False):
    if root:
        data, predictions = locked(root)
        observed, prior = evaluate(data, predictions), tabulate(data[CN])
        diagnostics = challenge(data, predictions, root)
    elif draft:
        raise ValueError("No inputs for generation")
    else:
        observed, prior = json.loads(RESULTS.read_text()), json.loads(FILE.read_text())
        diagnostics = json.loads(CHECKS.read_text())
    check(observed, prior)
    validate_challenge(diagnostics, observed)
    compare(RESULTS, observed, draft)
    compare(FILE, prior, draft)
    compare(CHECKS, diagnostics, draft)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Read-only tariff-test/v1 directory")
    parser.add_argument("--draft", action="store_true", help="Write aggregates to private storage")
    args = parser.parse_args()
    run(args.root, args.draft)
