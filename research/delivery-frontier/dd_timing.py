"""Earlier release or a lower fee, with and without an interruption."""

import argparse
import json
import sys
from datetime import date
from itertools import accumulate, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from data.evidence import anchors, archived, read  # noqa: E402

PLANS = ("old", "fee", "release", "both")


def reach(arrivals, slots):
    """Most jobs one arrival calendar allows. Slots expire and jobs wait."""
    a = list(accumulate(arrivals, initial=0))
    c = list(accumulate(slots, initial=0))
    if len(a) != len(c) or min((*arrivals, *slots), default=0) < 0:
        raise ValueError("Expected two nonnegative calendars of equal length")
    return min(x + c[-1] - y for x, y in zip(a, c, strict=True))


def accepted(design, part, slots, cap):
    """Each unit needs a released design, one other input and a slot."""
    return min(cap, reach(design, slots), reach(part, slots))


def plans(old, early, part, slots, cap, cheap):
    return {
        "old": accepted(old, part, slots, cap),
        "fee": accepted(old, part, slots, cheap),
        "release": accepted(early, part, slots, cap),
        "both": accepted(early, part, slots, cheap),
    }


def example(fee=40):
    """Fourteen units, seven slots a week, budget 140 and unit cost 10."""

    def batch(week):
        return [14 if t == week else 0 for t in range(4)]

    def slots(lost=None):
        return [0 if t == lost else 7 for t in range(4)]

    states = {
        "normal": (1, None),
        "last week of slots lost": (1, 3),
        "other input two weeks late": (3, None),
        "week opened by early release lost": (1, 1),
    }
    return {
        name: plans(batch(2), batch(1), batch(part), slots(lost), (140 - fee) // 10, 140 // 10)
        for name, (part, lost) in states.items()
    }


def choose(rows, ordered):
    """Score each single offer over the listed states. One choice serves them all.

    Missed is the most units short in any state. Regret is the most units lost
    against the better single offer for that state, seen in hindsight.
    """
    if not rows:
        raise ValueError("List at least one possible state")
    return {
        plan: {
            "missed": max(ordered - row[plan] for row in rows),
            "regret": max(max(row["fee"], row["release"]) - row[plan] for row in rows),
            "never_worse": all(row[plan] >= max(row["fee"], row["release"]) for row in rows),
        }
        for plan in ("fee", "release")
    }


def choices():
    states = normal, late, part, window = (
        "normal",
        "last week of slots lost",
        "other input two weeks late",
        "week opened by early release lost",
    )
    listed = {
        "normal or early loss": (normal, window),
        "normal or late loss": (normal, late),
        "all four": states,
        "late loss or late part": (late, part),
    }
    result = {name: choose([example()[x] for x in names], 14) for name, names in listed.items()}
    result["normal or late loss, fee 30"] = choose([example(30)[x] for x in (normal, late)], 14)
    return result


def laws(periods=3):
    """Exhaust small calendars. Count changes as well as violations."""
    jobs = list(product(range(2), repeat=periods))
    calendars = list(product(range(3), repeat=periods))
    total = {x: tuple(accumulate(x, initial=0)) for x in jobs}

    def below(x, y):
        return all(p <= q for p, q in zip(total[x], total[y], strict=True))

    earlier = [(a, b) for a in jobs for b in jobs if a != b and below(a, b)]
    losses = [
        (c, d)
        for c in calendars
        for d in calendars
        if all(x <= y for x, y in zip(d, c, strict=True))
    ]
    table = {(x, c): reach(x, c) for x in jobs for c in calendars}
    count = {
        name: {"cases": 0, "raised": 0, "lowered": 0}
        for name in ("fee", "input", "before", "after", "mixed")
    }
    witness = {}

    def note(name, change, case):
        row = count[name]
        row["cases"] += 1
        row["raised"] += change > 0
        row["lowered"] += change < 0
        if name == "mixed" and change:
            witness.setdefault("raised" if change > 0 else "lowered", case)

    def made(a, s, c, cap):
        return min(cap, table[a, c], table[s, c])

    # Every weakly delayed input together with every weakly smaller slot calendar.
    delays = [(s, z) for s in jobs for z in jobs if below(z, s)]
    for a, (s, z), (c, d), cap in product(jobs, delays, losses, range(3)):
        change = made(a, z, d, cap + 1) - made(a, z, d, cap)
        change -= made(a, s, c, cap + 1) - made(a, s, c, cap)
        note("fee", change, None)
    for (a, b), (s, z), c, cap in product(earlier, delays, calendars, range(1, 4)):
        change = made(b, z, c, cap) - made(a, z, c, cap)
        change -= made(b, s, c, cap) - made(a, s, c, cap)
        note("input", change, None)
    for (a, b), s, (c, d), cap in product(earlier, jobs, losses, range(1, 4)):
        if c == d:
            continue
        hit = [t for t in range(periods) if c[t] != d[t]]
        first = next((t for t in range(periods) if a[t]), periods)
        last = max((t for x in (a, b, s) for t in range(periods) if x[t]), default=0)
        change = made(b, s, d, cap) - made(a, s, d, cap)
        change -= made(b, s, c, cap) - made(a, s, c, cap)
        # A batch released in period t may use the slots of period t.
        if max(hit) < first:
            kind = "before"
        elif min(hit) >= last and sum(a) == sum(b):
            kind = "after"
        else:
            kind = "mixed"
        note(kind, change, {"old": a, "early": b, "part": s, "slots": c, "left": d, "cap": cap})
    return count, witness


def shift(design, other, days):
    """Sharp bounds on how much sooner a job is ready. Inputs are day intervals."""
    for low, high in (design, other):
        if low > high:
            raise ValueError("Reversed interval")
    if days < 0:
        raise ValueError("Expected an earlier release")
    return (
        min(days, max(0, (design[0] - other[1]).days)),
        min(days, max(0, (design[1] - other[0]).days)),
    )


def interval(pair):
    return tuple(date.fromisoformat(x) for x in pair)


def later(first, second):
    """Latest of two inputs, each known to an interval."""
    return tuple(max(x, y) for x, y in zip(first, second, strict=True))


def judge(case, days):
    """Bounds under each reading of who waits for the design.

    Free: no recorded input waits for it. Bound: the named inputs wait for it
    and move one for one, while every other input keeps its date.
    """
    design = interval(case["design"])
    inputs = {k: interval(v) for k, v in case["inputs"].items()}
    tied = set(case["may_wait_for_design"])
    if not inputs or not tied <= inputs.keys():
        raise ValueError("Name the other inputs and which may wait for the design")

    def latest(keys):
        result = (date.min, date.min)
        for key in keys:
            result = later(result, inputs[key])
        return result

    free = shift(design, latest(inputs), days)
    held = free
    if tied:
        held = shift(later(design, latest(tied)), latest(inputs.keys() - tied), days)
    return {"free": list(free), "bound": list(held)}


def results(record):
    counts, witness = laws()
    cases = {
        name: {str(days): judge(case, days) for days in record["days_earlier"]}
        for name, case in record["cases"].items()
    }
    storey = record["cases"]["borden-storey"]
    materials = interval(storey["inputs"]["materials"])
    start = date.fromisoformat(storey["planned_start"])
    return {
        "example": example(),
        "choices": choices(),
        "laws": counts,
        "witness": witness,
        "cases": cases,
        "storey_wait_days": [(start - materials[1]).days, (start - materials[0]).days],
    }


def check(root, register):
    for key, item in register.items():
        anchors(archived(root, key, item), item)
    return len(register), sum(len(item["checks"]) for item in register.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="private folder with the three archived PDFs")
    args = parser.parse_args()
    record = read(HERE / "timing.json")
    found = json.loads(json.dumps(results(record)))
    if found != read(HERE / "timing-results.json"):
        raise SystemExit("Results differ from timing-results.json")
    for name, row in found["example"].items():
        print(f"{name}: " + ", ".join(f"{plan} {row[plan]}" for plan in PLANS))
    for name, row in found["choices"].items():
        print(f"{name}: {row}")
    for name, row in found["laws"].items():
        print(f"{name}: {row['cases']:,} cases, {row['raised']:,} up, {row['lowered']:,} down")
    for name, row in found["cases"].items():
        print(f"{name}: {row}")
    print(f"Borden-Storey wait from materials to planned start: {found['storey_wait_days']} days")
    if args.check:
        files, passages = check(args.check, record["sources"])
        print(f"{files} files and {passages} passages match")


if __name__ == "__main__":
    main()
