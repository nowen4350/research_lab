"""Score the fixed study at the original clocks. No outcome-based substitutions."""

import argparse
from fractions import Fraction as F
from pathlib import Path

from bounds import THRESHOLD, all_pairs, break_count, difference, verdict, window
from frame import HERE, load, read, require, screen
from quarter_tables import agency, pull, select

SCENARIOS = {
    "receipt": dict(),
    "90": dict(day=90),
    "365": dict(day=365),
    "notice": dict(clock="notice"),
    "late": dict(timing="late"),
    "frame": dict(denominator="frame"),
}


def label(left, right):
    return f"{left}/{right}"


def percent(x):
    return round(float(100 * x), 4)


def compare(a, b):
    gap = difference(a, b)
    return dict(low=percent(gap[0]), high=percent(gap[1]), decision=verdict(gap))


def run(sample, locked, archive, official=None):
    campaigns = sample["campaigns"]
    active = [p for p in locked["pairs"] if p["group"] != "ineligible"]
    require(locked["primary_day"] == 180 and F(locked["minimum_lead"]) == THRESHOLD, "frozen rule")
    codes = {p[k] for p in active for k in ("left", "right")}
    audits = select(archive, codes, official)
    if official is not None:
        archive = archive | official["tables"]
    chosen = audits["chosen"]
    selected = {k: archive[v] for k, v in chosen.items()}
    audits["notice_mismatch"] = [
        k for k, d in selected.items() if d["notice"] != campaigns[k]["notice"]
    ]
    audits["population_mismatch"] = [
        k
        for k, d in selected.items()
        if any(row["population"] != campaigns[k]["population"] for row in d["rows"])
    ]
    audits["selected_rows"] = sum(len(d["rows"]) for d in selected.values())
    audits["n_records"] = sum(len(d["rows"]) for d in archive.values())
    pairs = {}
    totals = {}
    bounds = {}
    controls = {}
    for case, params in SCENARIOS.items():
        ranges = {}
        coverage = {}
        for k in sorted(codes):
            rows = selected.get(k, {}).get("rows", [])
            ranges[k], coverage[k] = window(campaigns[k], rows, **params)
        if case == "receipt":
            bounds = {
                k: dict(low=str(u), high=str(v), support=coverage[k])
                for k, (u, v) in ranges.items()
            }
        group = []
        for pair in active:
            lft, rgt = pair["left"], pair["right"]
            interval = compare(ranges[lft], ranges[rgt])
            if case == "frame" and interval["decision"] == "clears":
                n, m = campaigns[lft]["population"], campaigns[rgt]["population"]
                a, b = ranges[lft][0] * n, ranges[rgt][1] * m
                require(a.denominator == b.denominator == 1, "integer counts at frame denominators")
                k = break_count(int(a), int(b), n, m)
                require(k > 0, "strict lead")
                interval["first_error"] = k
            key = label(lft, rgt)
            pairs.setdefault(key, dict(group=pair["group"]))[case] = interval
            if pair["group"] == "primary":
                group.append(interval["decision"])
        control = difference(ranges["24V456"], ranges["24V457"])
        controls[case] = dict(
            low=percent(control[0]),
            high=percent(control[1]),
            flag=control[0] > THRESHOLD or control[1] < -THRESHOLD,
        )
        totals[case] = dict(
            result=all_pairs(group), **{k: group.count(k) for k in ("clears", "fails", "open")}
        )
    return dict(audit=audits, summary=totals, control=controls, intervals=bounds, pairs=pairs)


def audit(root=None):
    sample, locked = load()
    archive = read(HERE / "reports.json")
    official = read(HERE / "agency.json")
    old = run(sample, locked, archive)
    require(old == read(HERE / "pdf-results.json"), "initial PDF score")
    if root is not None:
        require(screen(root) == sample, "sampling frame")
        require(pull(root) == archive, "quarter rows changed")
        checked = agency(root.parent / "quarterly-v1", set(old["intervals"]))
        require(checked == official, "agency rows changed")
    report = run(sample, locked, archive, official)
    require(not report["audit"]["changes"], "reconcile campaign conflicts")
    require(report == read(HERE / "results.json"), "score differs")
    print(
        len(archive),
        "PDFs plus",
        official["rows_scanned"],
        "agency rows scanned,",
        report["audit"]["n_records"],
        "rows,",
        len(report["audit"]["chosen"]),
        "observed campaigns",
    )
    print("180 days", report["summary"]["receipt"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    audit(args.check)
