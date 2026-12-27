"""Compare creation minutes per test pass and audit a separate active-work counterexample."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from fractions import Fraction as F
from math import ceil, floor
from pathlib import Path
from statistics import mean

from pypdf import PdfReader

from data.evidence import anchors, normalized, read
from research.continuity.coding import arms, eligible, read_tasks

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "taskinputs-files.json"
RECORD = HERE / "taskinputs.json"


def enclose(low, high):
    """Round interval endpoints outwards."""
    if low > high:
        raise ValueError("Empty interval")
    return [floor(10000 * low) / 10000, ceil(10000 * high) / 10000]


def per_pass(totals, passed, pooled=None):
    """Intersect two arm totals with an optional interval for their sum."""
    (a, b), (c, d) = totals
    n, m = passed
    if pooled is not None:
        lo, hi = pooled
        a, b, c, d = max(a, lo - d), min(b, hi - c), max(c, lo - b), min(d, hi - a)
        if lo > hi:
            raise ValueError("Invalid pooled total")
    if min(a, c, n, m) <= 0 or a > b or c > d:
        raise ValueError("Infeasible arm totals or no passes")
    x, y, u, v = F(a, n), F(b, n), F(c, m), F(d, m)
    # If all control passes survive review, k surviving AI passes cost
    # [c/k, d/k] minutes each. Exclude ties and charge the rejected work.
    loss_limit, saving_limit = min(m, ceil(c / y) - 1), floor(d / x) + 1
    return {
        "without_ai_min": enclose(x, y),
        "with_ai_min": enclose(u, v),
        "saved_min": enclose(x - v, y - u),
        "with_over_without": enclose(u / y, v / x),
        "if_all_control_passes_survive_review": {
            "max_ai_passes_retained_for_definite_loss": loss_limit or None,
            "min_ai_passes_retained_for_definite_saving": saving_limit
            if saving_limit <= m
            else None,
        },
    }


def logging_change(data):
    # Printed pass means are whole minutes. The observed extrema and pooled
    # mean are tenths. Include half a last digit on both sides.
    low, high = (F(str(x)) for x in data["range_min"])
    mean_error, range_error = F(1, 2), F(1, 20)
    totals = []
    for n, p, t in zip(data["assigned"], data["passed"], data["pass_mean_min"], strict=True):
        if not 0 < p <= n or not 0 < low <= t <= high:
            raise ValueError("Invalid pass counts or times")
        totals.append(
            (
                p * (t - mean_error) + (n - p) * (low - range_error),
                p * (t + mean_error) + (n - p) * (high + range_error),
            )
        )
    avg = F(str(data["all_mean_min"]))
    pooled = [sum(data["assigned"]) * (avg + d) for d in (-range_error, range_error)]
    return {
        "source": "google.pdf",
        "setting": "Google, 2024. Engineers patch the same ten files in Cider V.",
        "unit": "developer workspace minutes per logging change passing all tests",
        "coverage": "All starters through last IDE interaction. Tests could be edited.",
        "bounds": "Observed time range, nearest printed unit. Sample accounting only.",
        "ai": "Three IDE features assigned on/off. Actual use and volume unreported.",
        "ai_calls_per_pass": None,
        "review_scenario": "Hypothetical independent gate. No extra time or retries.",
        "range_only": per_pass(totals, data["passed"]),
        "if_mean_covers_all_starters": per_pass(totals, data["passed"], pooled),
    }


def http_server(data):
    n0, n1 = data["assigned"]
    p0, p1 = data["passed"]
    t0, t1 = (F(str(v)) for v in data["pass_mean_min"])
    users = n1 - data["missed_signup"]
    if not (0 < p0 <= n0 and 0 < p1 < n1 and 0 <= users <= n1 and min(t0, t1) > 0):
        raise ValueError("Invalid Copilot counts or times")
    return {
        "source": "peng.pdf",
        "setting": "Upwork, 2022. Freelancers implement the same JavaScript HTTP server.",
        "unit": "elapsed minutes from repository creation to first 12/12 pass",
        "coverage": "Locked tests. Count task and survey finishers. Failure time unknown.",
        "pass_mean_min": data["pass_mean_min"],
        "ai": "Copilot assignment. Telemetry confirms suggestion acceptance in the arm.",
        "ai_calls_per_pass": None,
        "confirmed_users": users,
        "confirmed_users_among_ai_passes": [max(0, users + p1 - n1), min(users, p1)],
        "ai_nonpass_mean_min_at_tie_if_control_nonpasses_cost_zero": float(
            (t0 - t1) * p1 / (n1 - p1)
        ),
    }


def weighted(cells):
    """Give each side of a developer × forecast cell its smaller arm's count."""
    if not cells:
        raise ValueError("No comparable cells")
    forecast = F(0)
    initial, revision = [F(0), F(0)], [F(0), F(0)]
    for (_, size), pair in cells.items():
        weight = min(map(len, pair))
        forecast += weight * size
        for i, group in enumerate(pair):
            initial[i] += weight * mean(t.actual for t in group)
            revision[i] += weight * mean(t.review for t in group)
    return forecast, initial, revision


def matched(tasks):
    kept = [t for t in tasks if eligible(t) and t.review is not None]
    groups = defaultdict(list)
    for task in kept:
        if task.review < 0:
            raise ValueError("Negative revision minutes")
        groups[task.dev, task.expected].append(task)
    cells = {key: pair for key, g in groups.items() if all(pair := arms(g))}
    developers = {dev for dev, _ in cells}
    forecast, initial, revision = weighted(cells)
    changes = []
    for dev in developers:
        w, (a, b), (c, d) = weighted({k: v for k, v in cells.items() if k[0] != dev})
        changes.append(60 * (b + d - a - c) / w)
    return {
        "completed": list(map(len, arms(tasks))),
        "eligible_with_revision": list(map(len, arms(kept))),
        "retained": [sum(len(pair[i]) for pair in cells.values()) for i in (0, 1)],
        "developers": len(developers),
        "cells": len(cells),
        "weight_per_arm": sum(min(map(len, pair)) for pair in cells.values()),
        "forecast_min_per_arm": float(forecast),
        "weighted_initial_min": list(map(str, initial)),
        "weighted_revision_min": list(map(str, revision)),
        "omit_one_developer_ai_minus_control_min_per_60": enclose(min(changes), max(changes)),
        "omissions_slower_with_ai": sum(x > 0 for x in changes),
    }


def counterexample(data):
    scale = 60 / F(str(data["forecast_min_per_arm"]))
    initial = list(map(F, data["weighted_initial_min"]))
    revision = list(map(F, data["weighted_revision_min"]))
    total = [a + b for a, b in zip(initial, revision, strict=True)]

    def rates(values):
        return [round(float(v * scale), 4) for v in values]

    return {
        "sources": ["early.csv", "early.txt", "metr.pdf"],
        "setting": "METR, early 2025. Experienced maintainers work on different issues.",
        "unit": "author active minutes per 60 forecast unaided minutes of completed work",
        "coverage": "Completed issues with revision entries. Merge status unavailable.",
        "weight": "Minimum arm count within developer and exact unaided forecast.",
        "ai": "Access assigned by issue. No usage field in the released rows.",
        "initial_min": rates(initial),
        "revision_min": rates(revision),
        "total_min": rates(total),
        "ai_minus_control_min": round(float(scale * (total[1] - total[0])), 4),
    }


def extract(root, ledger):
    folder = root / ledger["directory"]
    if set(ledger["documents"]) != {"google.pdf", "peng.pdf", "early.csv", "early.txt", "metr.pdf"}:
        raise ValueError("Expected five study inputs")
    for name, item in ledger["documents"].items():
        path = folder / name
        if path.stat().st_size != item["bytes"] or (
            hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]
        ):
            raise ValueError(f"Changed input {name}")
        if "checks" in item:
            anchors(path, item, compact=True)

    def page(reader, number):
        return normalized(reader.pages[number - 1].extract_text(), compact=True)

    google = PdfReader(folder / "google.pdf")
    summary, results = page(google, 7), page(google, 8)
    (n,) = re.findall(r"(\d+)wereassignedtoeachcondition", summary)
    (limits,) = re.findall(r"rangedfrom([\d.]+)to([\d.]+)minutes", summary)
    (avg,) = re.findall(r"withameanof([\d.]+)minutes", summary)
    (t1, p1), (t0, p0) = re.findall(r"(\d+)min\(n=(\d+),se=", results)
    if f"{2 * int(n)}participantsworked" not in summary or (
        f"{int(p0) + int(p1)}participants(" not in summary
    ):
        raise ValueError("Trial counts do not reconcile")
    peng = page(PdfReader(folder / "peng.pdf"), 5)
    ((ai, control),) = re.findall(r"with(\d+)inthetreatedgroupand(\d+)incontrol", peng)
    ((fast, slow),) = re.findall(r"treatedgroupis([\d.]+)minutesand([\d.]+)minutes", peng)
    return {
        "google.pdf": {
            "assigned": [int(n), int(n)],
            "passed": [int(p0), int(p1)],
            "pass_mean_min": [int(t0), int(t1)],
            "range_min": list(map(float, limits)),
            "all_mean_min": float(avg),
        },
        "peng.pdf": {
            "assigned": [int(control), int(ai)],
            # Word counts checked against the page 3 and 5 anchors.
            "passed": [35, 35],
            "missed_signup": 5,
            "pass_mean_min": [float(slow), float(fast)],
        },
        "early.csv": matched(read_tasks(folder, "early")),
    }


def report(inputs):
    return {
        "stage": "software creation only",
        "arm_order": ["without_ai", "with_ai"],
        "caveat": (
            "Separate settings. One occupied developer per timed attempt is an assumption. "
            "External review, later defects and operational runtime excluded."
        ),
        "inputs": inputs,
        "logging_change": logging_change(inputs["google.pdf"]),
        "http_server": http_server(inputs["peng.pdf"]),
        "counterexample": counterexample(inputs["early.csv"]),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--save", action="store_true")
    args = cli.parse_args()
    if args.save and not args.root:
        cli.error("--save requires --root")
    ledger = read(LEDGER)
    inputs = extract(args.root, ledger) if args.root else read(RECORD)["inputs"]
    result = report(inputs)
    if args.save:
        RECORD.write_text(json.dumps(result, indent=2) + "\n")
    elif result != read(RECORD):
        raise ValueError("Task inputs changed")
    print(result["logging_change"]["if_mean_covers_all_starters"])
    print("HTTP minutes", result["http_server"]["pass_mean_min"])
    print("Matched issues", inputs["early.csv"]["retained"], result["counterexample"]["total_min"])
    if args.root:
        print(len(ledger["documents"]), "archived inputs checked")


if __name__ == "__main__":
    main()
