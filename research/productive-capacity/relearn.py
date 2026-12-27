"""Can a simulator choose a controller and tell us which omission to repair first?"""

import argparse
import json
import re
from fractions import Fraction
from itertools import permutations
from math import comb, prod
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "relearn-files.json"
SAVED = HERE / "relearn.json"
TRIALS = 50
ROWS = {
    "distillation": "W/o Distillation",
    "impedance": "W/o Imp. Ctr.",
    "motion_rewards": "W/o Reg.",
    "randomization": "W/o Rand.",
    "full": "Ours",
}


def openings(doc):
    """Read Table III in percentage points. Keep all attempts, even failed grasps."""
    notes = [c["text"] for c in doc["checks"] if c["page"] == 5]
    lines = [c["text"] for c in doc["checks"] if c["page"] == 6]
    if not {"50 experiments", "500 runs in total"} <= set(notes) or (
        "Methods OpenDoor+ OpenDrawer+ Train Test Real Train Test Real" not in lines
    ):
        raise ValueError("Check the denominator and order of tasks")
    tasks = {"door": {}, "drawer": {}}
    for arm, label in ROWS.items():
        (row,) = (s.removeprefix(label + " ") for s in lines if s.startswith(label + " "))
        if not re.fullmatch(r"(?:0\.\d\d ){5}0\.\d\d", row):
            raise ValueError(f"Check precision and columns for {label}")
        cells = [int(x[-2:]) for x in row.split()]
        for task, start in zip(tasks.values(), (0, 3), strict=True):
            train, test, real = cells[start : start + 3]
            if real * TRIALS % 100:
                raise ValueError("Physical rate incompatible with trial count")
            task[arm] = (train, test, real)
    return tasks


def selection(ordered_successes, n, k):
    """Exact probabilities of the fewest successes in samples of k, ties to earlier arm.

    Draw k without replacement from each arm's n trials. Counts suffice even if the
    original trials were correlated. No sampling model for future sites is implied.
    """
    if not ordered_successes or not 0 <= k <= n or any(x < 0 or x > n for x in ordered_successes):
        raise ValueError("Invalid pilot population or budget")
    ways = [[comb(x, c) * comb(n - x, k - c) for c in range(k + 1)] for x in ordered_successes]
    total = comb(n, k) ** len(ways)
    probabilities = []
    for i, row in enumerate(ways):
        # Every earlier arm must score strictly more. Later arms may tie.
        wins = sum(
            w * prod(sum(other[c + (j < i) :]) for j, other in enumerate(ways) if j != i)
            for c, w in enumerate(row)
        )
        probabilities.append(Fraction(wins, total))
    if sum(probabilities) != 1:
        raise ValueError("Pilot choices must partition the sample space")
    return probabilities


def margin_limit(scores):
    """Uniform absolute error must be strictly below half the gap to preserve first place."""
    first, second = sorted(scores, reverse=True)[:2]
    return (first - second) / 2


def compare(target, donor):
    """Deploy by maximum test score. For a single restoration, prioritize the largest loss."""
    full = target["full"]
    losses = {
        name: [a - b for a, b in zip(full, row, strict=True)]
        for name, row in target.items()
        if name != "full"
    }
    order = sorted(losses, key=lambda name: -losses[name][1])
    hardware = {name: losses[name][2] for name in order}

    def draw(k, ranking):
        counts = [donor[name][2] * TRIALS // 100 for name in ranking]
        return dict(zip(ranking, selection(counts, TRIALS, k), strict=True))

    def gain(probabilities):
        return sum(p * hardware[name] for name, p in probabilities.items())

    pilot = {k: gain(draw(k, order)) for k in (0, 1, 5, 10, 25, TRIALS)}
    tie_rules = [gain(draw(5, ranking)) for ranking in permutations(order)]
    # Each donor trial costs one forgone acceptance in this scenario. N is the
    # subsequent volume per arm, only one of the four gets restored.
    edge = pilot[5] - pilot[0]
    breakeven = 100 * 5 * len(order) // edge + 1 if edge > 0 else None
    # Stress a response on the target alone. Make the hardware priority one
    # success better than the arm the simulator wanted to fix.
    priority = max(order, key=hardware.get)
    regret = hardware[priority] - hardware[order[0]]
    flips = regret * TRIALS // 100 + 1
    response = edge - draw(5, order)[priority] * Fraction(100 * flips, TRIALS)
    runner_up = max(row[2] for name, row in target.items() if name != "full")
    return {
        "full_pct": list(full),
        "sim_pick": max(target, key=lambda name: target[name][1]),
        "physical_pick": max(target, key=lambda name: target[name][2]),
        "loss_pp": losses,
        "sim_repair": order[0],
        "physical_repair": priority,
        "regret_pp": regret,
        "strict_error_limit_pp": {
            "deploy": margin_limit(row[2] for row in target.values()),
            # The common full rate cancels when ranking two restoration gains.
            "repair": margin_limit(hardware.values()),
        },
        "uniform_gain_pp": sum(hardware.values()) / len(order),
        "gain_pp_by_total_donor_trials": {
            str(k * len(order)): round(float(value), 6) for k, value in pilot.items()
        },
        "pilot20": {
            "gain_over_sim_pp": round(float(edge), 6),
            "tie_orders": len(tie_rules),
            "gain_range_pp": [round(float(f(tie_rules)), 6) for f in (min, max)],
            "first_profitable_volume_per_arm": breakeven,
            "recovered_successes_in_priority_arm": flips,
            "gain_over_sim_after_recovery_pp": round(float(response), 6),
        },
        "extra_cycle_time_tie_pct": round(100 * (full[2] / runner_up - 1), 3),
    }


def figure5(path):
    """Read the two vector panels in this PDF only. Use axis ticks, never image pixels."""
    from pypdf import PdfReader

    objects = PdfReader(path).pages[6]["/Resources"]["/XObject"]
    chart = " ".join(objects["/Im5"].get_data().decode("ascii").split())
    labels = re.findall(r"\((Default|Socks|Grass|Sidewalk)\)", chart)
    if labels != ["Default", "Socks", "Grass", "Sidewalk"] * 2:
        raise ValueError("Changed Figure 5 conditions")
    ticks = re.findall(r"45\.121875 ([\d.]+) l B .{1,100}?\[ \(([\d.]+)\) \] TJ", chart)
    bars = re.findall(
        r"rg [\d.]+ ([\d.]+) m [\d.]+ [\d.]+ l [\d.]+ ([\d.]+) l [\d.]+ [\d.]+ l h f",
        chart,
    )
    values = []
    for panel, axis in enumerate((ticks[:5], ticks[5:])):
        step = (0.5, 1)[panel]
        if [float(t) for _, t in axis] != [step * j for j in range((5, 7)[panel])]:
            raise ValueError("Changed Figure 5 axis")
        origin, unit = float(axis[0][0]), float(axis[int(1 / step)][0])
        heights = [
            round(100 * (float(y) - origin) / (unit - origin))
            for b, y in bars
            if float(b) == origin
        ]
        if len(heights) != 8:
            raise ValueError("Expected eight Figure 5 bars per panel")
        values.extend([heights[:4], heights[4:]])
    return {label: [v[i] for v in values] for i, label in enumerate(labels[:4])}


def walking(doc):
    """Cross-check the default bars against Table I, then exclude them from the shift test."""

    def means(page, prefix):
        return [
            [int(100 * Fraction(x)) for x in re.findall(r"(\d+\.\d+) ±", row["text"])]
            for row in doc["checks"]
            if row["page"] == page and row["text"].startswith(prefix)
        ]

    human, cube_human = means(6, "Human-Designed")
    average, cube_average = means(6, "Our Method (Average)")
    (best,) = means(6, "Our Method (Best)")
    (with_prompt,) = means(27, "Yes (")
    (without_prompt,) = means(27, "No (")
    bars = doc["figure5"]
    if set(bars) != {"Default", "Socks", "Grass", "Sidewalk"} or bars["Default"] != [
        best[0],
        human[0],
        best[1],
        human[1],
    ]:
        raise ValueError("Check the Figure 5 legend and Table I")
    return {
        "prompt_effect_cm_s_sim_real": [
            a - b for a, b in zip(with_prompt, without_prompt, strict=True)
        ],
        "average_minus_human_cm_s": average[0] - human[0],
        "best_minus_average_cm_s": best[0] - average[0],
        "shift_gain_cm_s_and_cm": {
            name: [a - b, c - d] for name, (a, b, c, d) in bars.items() if name != "Default"
        },
        "cube_average_minus_human_rad_and_seconds": [
            (a - b) / 100 for a, b in zip(cube_average, cube_human, strict=True)
        ],
    }


def results(documents):
    tasks = openings(documents["watch.pdf"])
    return {
        "columns": ["train_sim", "test_sim", "hardware"],
        "physical_trials": len(tasks) * len(ROWS) * TRIALS,
        "door": compare(tasks["door"], tasks["drawer"]),
        "drawer": compare(tasks["drawer"], tasks["door"]),
        "dreureka": walking(documents["dreureka.pdf"]),
    }


def check(root=None):
    ledger = read(LEDGER)
    docs = ledger["documents"]
    if ledger["directory"] != "relearn/v1" or set(docs) != {
        "watch.pdf",
        "dreureka.pdf",
        "rtc.html",
    }:
        raise ValueError("Incomplete ledger")
    for name, doc in docs.items():
        if (
            not doc["checks"]
            or not re.fullmatch(r"[0-9a-f]{64}", doc["sha256"])
            or not doc["url"].startswith("https://arxiv.org/")
            or not name.endswith("." + doc["format"])
            or doc["bytes"] <= 0
        ):
            raise ValueError(f"Incomplete document {name}")
    if root is not None:
        for name, doc in docs.items():
            path = archived(root / ledger["directory"], Path(name).stem, doc)
            anchors(path, doc, compact=True)
            if name == "dreureka.pdf" and figure5(path) != doc["figure5"]:
                raise ValueError("Figure 5 differs from the recorded bars")
        print(
            f"Verified {len(docs)} files, {sum(len(d['checks']) for d in docs.values())} "
            "passages and 16 vector bars."
        )
    if results(docs) != read(SAVED):
        raise ValueError("Relearn results changed")
    print("Replayed 10 cells covering 500 reported trials, two pilot directions and three shifts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--root", type=Path, help="also verify archived inputs under ROOT/relearn/v1")
    mode.add_argument("--print", action="store_true", help="emit recomputed results from Git")
    args = parser.parse_args()
    if args.print:
        print(json.dumps(results(read(LEDGER)["documents"]), indent=2))
    else:
        check(args.root)
