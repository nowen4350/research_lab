"""Independent annual, quarterly, and dual-quantity scoring at Japan's national resolution."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
import numpy as np
from trade_signal import compare
from trade_signal_data import HERE, sha
from trade_signal_japan import (
    LOCK,
    SECTIONS,
    freeze,
    label,
    load,
    retained,
    verify,
)
from trade_signal_score import Scored, advantage, brier, ranks, rounded

from data.evidence import read

RESULTS = HERE / "trade_signal_japan_results.json"


def quarter_check(b, z):
    """Carry forward net outside changes for the cumulative test only."""
    results = [True, True]
    d, g = 0, 0
    for start in range(0, 12, 3):
        period = slice(start, start + 3)
        fall = sum(b.us.q[period]) - sum(z.us.q[period])
        gain = sum(sum(r.q[period]) for r in z.alt) - sum(sum(r.q[period]) for r in b.alt)
        d += fall
        g += gain
        if d > 0 and g < d:
            results[0] = False
        if fall > 0 and gain < fall:
            results[1] = False
    return tuple(results)


def sections(hs):
    return next(j for j, (lo, hi) in SECTIONS.items() if lo <= int(hs[:2]) <= hi)


def masked(root):
    blocked = set()
    for y in (2024, 2025):
        for s in SECTIONS:
            with (root / f"{y}-{s}.csv").open(encoding="ascii", newline="") as f:
                for r in csv.DictReader(f):
                    k = r["HS"].strip("'")
                    if not k.isdigit():
                        blocked.add(k[:2])
    return blocked


def stress(base, end, blocked):
    c = Counter()
    for k, b in base.items():
        if not b.eligible():
            continue
        c["eligible"] += 1
        z = end.get(k)
        v = label(b, z)
        if not v:
            c["absent" if not z else "changed_units"] += 1
            continue
        c["observed"] += 1
        if k[:2] not in blocked:
            c["unmasked"] += 1
            c["unmasked_losses"] += int(v["loss"])
            c["unmasked_full"] += int(v.get("full", False))
        if b.units[0] == "NO":
            c["dual_observed"] += 1
            number = label(b, z, number=True)
            if not number:
                c["no_count_baseline"] += 1
            else:
                c["count_losses"] += int(number["loss"])
                c["count_full"] += int(number.get("full", False))
                c["dual_mass_losses"] += int(v["loss"])
                c["dual_mass_full"] += int(v.get("full", False))
                if v["loss"] and number["loss"]:
                    c["both_lost"] += 1
                    c[f"both_lost_kg{int(v['full'])}_no{int(number['full'])}"] += 1
                if v.get("full") and not number["loss"]:
                    c["mass_full_no_count_loss"] += 1
        if not v["loss"]:
            continue
        c["loss"] += 1
        c["annual"] += int(v["full"])
        c["us_exit"] += int(not z.us.value)
        if v["full"]:
            cum, each = quarter_check(b, z)
            c["cumulative"] += int(cum)
            c["each"] += int(each)
            c["both_quarter_checks"] += int(cum and each)
    return dict(c)


def at_six(base, end):
    groups = defaultdict(list)
    for k in sorted(base.keys() | end.keys()):
        groups[k[:6]].append(k)
    c = Counter()
    for keys in groups.values():
        c["union"] += 1
        if any(
            k not in base
            or k not in end
            or base[k].units != end[k].units
            or base[k].units[1] != "KG"
            for k in keys
        ):
            continue
        c["stable"] += 1
        u = sum(base[k].us.kg for k in keys)
        if u < 10_000 or sum(base[k].us.value for k in keys) < 10_000:
            continue
        kind = "single" if len(keys) == 1 else "multiple"
        c[kind + "_eligible"] += 1
        changes = [(base[k].us.kg - end[k].us.kg, end[k].kg - base[k].kg) for k in keys]
        d, g = map(sum, zip(*changes, strict=True))
        if d * 10 < 3 * u:
            continue
        c[kind + "_loss"] += 1
        if g >= d:
            c[kind + "_full"] += 1
            c[kind + "_full_exact"] += int(all(b >= a for a, b in changes if a > 0))
    return dict(c)


def assessment(rows, challenger=None):
    names = list(rows[0].p)
    errors = brier(rows, names)
    avg = errors.mean(axis=0)
    result = {
        "n": len(rows),
        "yes": sum(r.y for r in rows),
        "brier": {k: rounded(v) for k, v in zip(names, avg, strict=True)},
        "ranks": ranks(rows, names),
    }
    if challenger is None:
        return result
    main = names.index(challenger)
    simple = [i for i, name in enumerate(names) if name != challenger]
    levels, index, n = np.unique([r.hs[:4] for r in rows], return_inverse=True, return_counts=True)
    sums = np.zeros((len(levels), len(names)))
    np.add.at(sums, index, errors)
    if len(levels) < 2:
        raise ValueError("No independent family comparisons")
    rng = np.random.default_rng(301)
    boot = []
    for _ in range(50):
        draws = rng.integers(len(levels), size=(100, len(levels)))
        score = sums[draws].sum(axis=1) / n[draws].sum(axis=1)[:, None]
        boot.extend(advantage(score, main, simple))
    sections_by_row = np.array([sections(r.hs) for r in rows])
    changes = {}
    for s in SECTIONS:
        if not (sections_by_row == s).any():
            continue
        delta = advantage(errors[sections_by_row != s].mean(axis=0), main, simple)
        changes[str(s)] = rounded(delta)
    gain = advantage(avg, main, simple)
    bounds = np.quantile(boot, [0.025, 0.975])
    result.update(
        gain=rounded(gain),
        best=names[min(simple, key=lambda i: avg[i])],
        families=len(levels),
        resample=list(map(rounded, bounds)),
        omit_section=changes,
    )
    return result


def score(root):
    receipt, data, scores, later = freeze(root)
    if receipt != read(LOCK):
        raise ValueError("Japanese predictions changed")
    verify(root, holdout=True)
    end, info = load(root, 2025)
    base = data[2024]
    blocks = masked(root)
    report = {
        "2025": info,
        "quantities": stress(base, end, blocks),
        "six_digits": at_six(base, end),
        "masked_chapters": len(blocks),
    }
    paths = [str(root / f"{t}-{s}.csv") for t in (2024, 2025) for s in SECTIONS]
    with duckdb.connect(config={"threads": 1}) as con:
        cursor = con.execute((HERE / "trade_signal_japan.sql").read_text(), {"paths": paths})
        totals = dict(zip([k[0] for k in cursor.description], cursor.fetchone(), strict=True))
        if not totals or any(report["quantities"][k] != v for k, v in totals.items()):
            raise ValueError("Independent totals disagree", totals)
        print("Independent totals checked", len(totals))
    for name, forecasts in scores.items():
        rows = []
        for r, p in forecasts:
            y = (label(r.line, end.get(r.hs)) or {}).get(name)
            if y is not None:
                rows.append(Scored(2025, r.hs, y, p))
        report[name] = assessment(rows, "monthly")
    follow = []
    transitions = Counter()
    for k, b, m, p in later:
        filled = label(b, m)["full"]
        state = "retain" if filled else "catch_up"
        transitions[state + "_eligible"] += 1
        y = retained(b, m, end.get(k))
        if y is not None:
            follow.append(Scored(2025, k, y, p))
            transitions[state + "_known"] += 1
            transitions[state] += int(y)
            transitions[state + "_and_us_low"] += int(y and label(b, end[k])["loss"])
    report["later"] = assessment(follow)
    report["later"]["transitions"] = dict(transitions)
    return report


def check(r):
    lock = read(LOCK)
    if lock["files"] != {name: sha(HERE / name) for name in lock["files"]}:
        raise ValueError("Changed prediction inputs")
    q = r["quantities"]
    results = r["full"]
    if not (
        0 < q["annual"] < q["loss"]
        and q["observed"] == r["loss"]["n"]
        and q["eligible"] == lock["predicted"]
        and q["loss"] == r["loss"]["yes"] == results["n"]
        and q["annual"] == results["yes"]
        and q["both_quarter_checks"] <= q["annual"]
        and q["both_lost"] == sum(v for k, v in q.items() if k.startswith("both_lost_kg"))
    ):
        raise ValueError("Quantity counts drifted")
    print("Japan", lock["probabilities"], "probabilities.", q["annual"], "/", q["loss"], "covered")
    print("Monthly gain", results["gain"], "vs", results["best"], results["resample"])
    print("Primary pass", results["gain"] >= 0.002 and results["resample"][0] > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    if args.draft and not args.root:
        raise ValueError("No national inputs")
    report = score(args.root) if args.root else read(RESULTS)
    check(report)
    compare(RESULTS, report, args.draft)
