"""Compare Lean's formula and Prolog's constraints with individual assignments."""

import json
import subprocess
from collections import defaultdict
from itertools import product
from pathlib import Path

import spillover

HERE = Path(__file__).resolve().parent


def bounds(n, successes, marked):
    if not 0 <= successes <= n or not 0 <= marked <= n:
        raise ValueError("Successes and marked units must be counts between zero and n")
    return -min(marked, successes), min(marked, n - successes)


def possible(limit):
    """Build populations one unit at a time, merging identical aggregate states."""
    result = {}
    states = {(0, 0, 0)}
    units = [(s, m, other - s) for s, m, other in product((0, 1), repeat=3) if m or other == s]
    for n in range(limit + 1):
        outcomes = defaultdict(set)
        for s, m, d in states:
            outcomes[s, m].add(d)
        for (s, m), values in outcomes.items():
            result[n, s, m] = sorted(values)
        states = {(s + a, m + b, d + c) for s, m, d in states for a, b, c in units}
    return result


def check(limit, oracle=None):
    rows = possible(limit)
    if not rows or len(rows) != sum(k * k for k in range(1, limit + 2)):
        raise ValueError("Incomplete population enumeration")
    for counts, values in rows.items():
        low, high = bounds(*counts)
        if values != list(range(low, high + 1)):
            raise ValueError(f"Counterexample to proposed formula at {counts}")
    if oracle is not None and oracle != rows:
        raise ValueError("Prolog and Python disagree")
    return len(rows)


def prolog(goal):
    run = subprocess.run(
        ["swipl", "-q", "-s", "warning.pl", "-g", goal, "-t", "halt"],
        cwd=HERE,
        capture_output=True,
        text=True,
        check=True,
    )
    return [json.loads(line) for line in run.stdout.splitlines()]


def allocations(a, b, target):
    """Check a proposed overlap using only the two reports' category counts."""
    caps = [min(i, j) for i, j in zip(a, b, strict=True)]
    if not caps or min(*caps, target) < 0:
        raise ValueError("Need nonnegative counts for matching categories")
    # Enumerate only the possible values per category at this total.
    slack = sum(caps) - target
    choices = [range(max(0, n - slack), n + 1) for n in caps]
    return [list(v) for v in product(*choices) if sum(v) == target]


def cohorts():
    sites = ("intrahepatic", "extrahepatic", "gallbladder", "ampullary")
    rows = {
        row["source"]: [row["groups"][s] for s in sites]
        for row in json.loads((HERE / "cohorts.json").read_bytes())
        if row["scope"] == "analysis" and row["axis"] == "primary site"
    }
    later = rows["PMID 42583118"]
    candidates = {15: rows["PMID 39772829"], 16: rows["PMID 39532185"]}
    return [[i, allocations(later, earlier, 53)] for i, earlier in candidates.items()]


def main():
    subprocess.run(["lean", "-DwarningAsError=true", "Warning.lean"], cwd=HERE, check=True)
    rows = {}
    for n, s, m, effects in prolog("emit"):
        if (n, s, m) in rows:
            raise ValueError("Repeated counts")
        rows[n, s, m] = effects
    print(check(10, rows), "population summaries agree across both enumerations and the formula")
    counts, linked, queues = spillover.verify(
        10, spill=prolog("spill_emit"), vehicle=prolog("vehicle_emit")
    )
    print(f"Verified {counts} spillover summaries, {linked} linked summaries and {queues} queues.")
    possible_reuse = cohorts()
    if possible_reuse != prolog("cohorts"):
        raise ValueError("Different feasible overlaps between cohorts")
    for ref, counts in possible_reuse:
        print(f"Reference {ref} permits {len(counts)} allocations of 53 across tumor sites")


if __name__ == "__main__":
    main()
