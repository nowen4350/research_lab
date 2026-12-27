"""Score the frozen SIMPLER decisions at the precision published in Tables IV and V."""

import argparse
import json
import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

import sim_choice as design
from bottleneck_data import verify
from pypdf import PdfReader

from data.evidence import normalized, read

HERE = Path(__file__).resolve().parent
RESULT = HERE / "sim-choice-results.json"
FILES = HERE / "sim-choice-files.json"


def physical(path, lines):
    """The PDF appends superscript note 2 to a printed zero in the Begin row."""
    pages = PdfReader(path).pages
    words = normalized(pages[17].extract_text())
    if "2after running 2 real evaluation trials" not in words or "damage the robot" not in words:
        raise ValueError("Recheck the scope of the stopped test")
    runs = []

    def mark(text, cm, tm, font, size):
        if text.strip():
            runs.append((text.strip(), tm[5], size))

    pages[18].extract_text(visitor_text=mark)
    (begin,) = (i for i, (text, _, _) in enumerate(runs) if text.startswith("RT-1 (Begin) 0.200"))
    base, y, size = runs[begin]
    note, raised, small = runs[begin + 1]
    if not (base.endswith(" 0.000") and note == "2" and raised > y and small < size):
        raise ValueError("Verify the superscript before correcting the parser")
    if lines[7] != "Real Eval" or lines[42] != "Real Eval":
        raise ValueError("Different real evaluation section")
    fixed = list(lines)
    fixed[13], count = re.subn(r" 0\.0002 0\.000$", " 0.000 0.000", fixed[13])
    if count != 1:
        raise ValueError("Expected exactly one attached superscript")
    return {
        "google": design.parse(fixed, 8, design.GOOGLE, 9, (3, 4, 7, 8)),
        "widow": design.parse(fixed, 43, design.WIDOW, 8, (1, 3, 5, 7)),
    }


def decisions(proposals, observed, exclude=None):
    """Return private rows in per mille. Always choose before attaching real scores."""
    expected = proposals["inputs"]
    n = len(expected) - int(exclude is not None)
    if len(expected) != len(observed) or n < 1:
        raise ValueError("Menu mismatch")
    curve = defaultdict(list)
    cases = None
    for menu, choice in proposals["choices"]:
        if exclude in menu:
            continue
        rows = []
        for j, winners in enumerate(choice["top_two"]):
            values = [observed[i][j] for i in menu]
            won = winners[0]
            rows.append(
                {
                    "selected": observed[won][j],
                    "fixed": observed[choice["single"]][j],
                    "uniform": Fraction(sum(values), len(values)),
                    "upper": max(values),
                    "two": max(observed[i][j] for i in winners),
                    "sim": expected[won][j],
                }
            )
        curve[len(menu)].append(sum(x["selected"] for x in rows))
        if len(menu) == n:
            cases = rows
    if cases is None or sorted(curve) != list(range(1, n + 1)):
        raise ValueError("Incomplete choices")
    return cases, [mean(curve[i]) / 40 for i in range(1, n + 1)]


def sensitivity(proposals, observations):
    """Exploratory. Hold the decision rule fixed and allow each real rate to drift."""
    rows = proposals["inputs"]
    choice = proposals["choices"][-1][1]
    fixed = choice["single"]
    picked = [best[0] for best in choice["top_two"]]
    unequal = sum(i != fixed for i in picked)
    ties = int(sum(sum(row) == sum(rows[fixed]) for row in rows) > 1)
    ties += sum(sum(row[j] == rows[i][j] for row in rows) > 1 for j, i in enumerate(picked))
    gain = [observations[i][j] - observations[fixed][j] for j, i in enumerate(picked)]
    return {
        "different_choices": unequal,
        "tied_decisions": ties,
        "task_gains_pp": [x / 10 for x in gain],
        "sufficient_error_limit_pp": abs(sum(gain)) / (20 * unequal) if unequal else None,
    }


def summarize(rows):
    def average(key):
        return mean(row[key] for row in rows) / 10

    losses = [(row["upper"] - row["selected"]) / 10 for row in rows]
    return {
        "families": len(rows),
        "matches": losses.count(0),
        "fixed_matches": sum(row["fixed"] == row["upper"] for row in rows),
        **{k: round(float(average(k)), 5) for k in rows[0]},
        "loss_pp": round(mean(losses), 5),
        "max_loss_pp": max(losses),
        "selected_minus_fixed_pp": round(average("selected") - average("fixed"), 5),
        "selected_bias_pp": round(average("sim") - average("selected"), 5),
    }


def score(path):
    lines = design.table(path)
    receipt, payload = design.seal(lines)
    if receipt != read(design.LOCK):
        raise ValueError("Mismatch in protocol, reader, PDF or predicted choices")
    choices = json.loads(payload)
    observed = physical(path, lines)
    summaries, matched, extra = {}, {}, {}
    for key, proposals in choices.items():
        robot, _ = key.split("_")
        rows, curve = decisions(proposals, observed[robot])
        summaries[key] = {
            **summarize(rows),
            "by_menu_size": [round(x, 5) for x in curve],
            "nondecreasing": curve == sorted(curve),
        }
        matched[key] = rows
        extra[key] = sensitivity(proposals, observed[robot])

    first = matched["google_visual"]
    leave_one = [
        summarize(first[:i] + first[i + 1 :])["selected_minus_fixed_pp"] for i in range(len(first))
    ]
    reduced, _ = decisions(choices["google_visual"], observed["google"], exclude=5)
    return {
        "setups": summaries,
        "both_visual": summarize(first + matched["widow_visual"]),
        "omit_one_task_pp": leave_one,
        "exclude_early_checkpoint": summarize(reduced),
        "post_hoc": extra,
    }


def validate(actual):
    if set(actual["setups"]) != set(design.SCREENS):
        raise ValueError("Expected all four simulation comparisons")
    for key, rec in actual["setups"].items():
        curve = rec["by_menu_size"]
        extra = actual["post_hoc"][key]
        different = extra["different_choices"]
        gain = extra["task_gains_pp"]
        delta = rec["selected_minus_fixed_pp"]
        if not (
            rec["families"] == 4 == len(gain)
            and len(curve) == len(design.SCREENS[key][1])
            and all(0 <= value <= 100 for value in curve)
            and abs(curve[0] - rec["uniform"]) < 0.00002
            and curve[-1] == rec["selected"]
            and (sorted(curve) == curve) == rec["nondecreasing"]
            and sum(x != 0 for x in gain) <= different <= len(gain)
            and 0 <= extra["tied_decisions"] <= 5
            and abs(mean(gain) - delta) < 0.00002
            and (
                abs(extra["sufficient_error_limit_pp"] * different - 2 * abs(delta)) < 0.00002
                if different
                else extra["sufficient_error_limit_pp"] is None
            )
        ):
            raise ValueError(f"Recheck choice curve or sensitivity for {key}")
    left, right = [actual["setups"][k + "_visual"] for k in ("google", "widow")]
    both = actual["both_visual"]
    if both["families"] != 8 or any(
        abs((left[k] + right[k]) / 2 - both[k]) > 0.00002
        for k in ("selected", "fixed", "upper", "uniform", "sim", "two")
    ):
        raise ValueError("Pooled task weights changed")
    diffs = actual["post_hoc"]["google_visual"]["task_gains_pp"]
    if [round((sum(diffs) - v) / 3, 5) for v in diffs] != actual["omit_one_task_pp"]:
        raise ValueError("Changed leave-one-out comparison")
    for rec in [
        *actual["setups"].values(),
        actual["both_visual"],
        actual["exclude_early_checkpoint"],
    ]:
        if not (
            0 <= rec["selected"] <= rec["two"] <= rec["upper"] <= 100
            and 0 <= rec["fixed"] <= rec["upper"]
            and 0 <= rec["uniform"] <= rec["upper"]
            and 0 <= rec["matches"] <= rec["families"]
            and 0 <= rec["fixed_matches"] <= rec["families"]
            and rec["loss_pp"] <= rec["max_loss_pp"] <= 100
            and abs(rec["selected"] - rec["fixed"] - rec["selected_minus_fixed_pp"]) < 0.00002
            and abs(rec["sim"] - rec["selected"] - rec["selected_bias_pp"]) < 0.00002
            and abs(rec["upper"] - rec["selected"] - rec["loss_pp"]) < 0.00002
        ):
            raise ValueError("Recheck paired totals and decision loss")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--root", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    if args.write and not args.root:
        parser.error("Supply PDF to write results")
    receipt = read(design.LOCK)
    if (
        receipt["reader_sha256"] != design.digest(HERE / "sim_choice.py")
        or receipt["protocol_sha256"] != design.digest(HERE / "sim-choice-protocol.md")
        or sum(receipt["menus"].values()) != 140
    ):
        raise ValueError("Revisit the locked choices")
    if args.root:
        docs = read(FILES)["documents"]
        count = verify(args.root / "robotpairs/work", docs)
        if (len(docs), count) != (4, 23):
            raise ValueError("Recheck coverage of robotic comparisons")
        print(f"Verified {len(docs)} files and {count} passages.")
    out = score(args.root / "robotpairs/work/simpler.pdf") if args.root else read(RESULT)
    validate(out)
    if args.write:
        args.write.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    elif out != read(RESULT):
        raise ValueError("Different hardware results")
    print("Checked the prediction receipt, four setups and eight paired task families.")
    if args.root:
        print("Regenerated 140 simulated menus, matched the digest and rescored hardware.")
