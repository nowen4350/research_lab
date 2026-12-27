"""Simultaneous service on the affordable graph. Certify each maximum with a vertex cover."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import chain
from pathlib import Path

from host_plan import digest
from host_quotes import CAP, DIR, SG, US, batch

from data.evidence import read

GRAPH = DIR / "host-graph.json"
RESULT = DIR / "host-slots.json"
MODES = ("all", "outsideCN", "outsideCS", "outsideUS", "us", "cnsg")
CAPS = (1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 24, 32, 48, 66, 89)


def graph(items, cap=CAP, keep=lambda z: True):
    """Aggregate equivalent menus and de-identify hosts. Publish no prices or row identifiers."""
    labels = {}
    rows = []
    for item in items:
        choices = set()
        for offer in item.eligible(cap):
            if not keep(offer):
                continue
            place = offer.country
            value = place if place in US | SG else ("rest" if place else "unknown")
            if labels.setdefault(offer.name, value) != value:
                raise ValueError("Conflicting headquarters")
            choices.add(offer.name)
        rows.append((item.group, choices))
    # The projection needs stable IDs across this graph alone.
    providers = sorted(labels, key=lambda k: digest([k]))
    numbers = {p: i + 1 for i, p in enumerate(providers)}
    counts = Counter((k, tuple(sorted(numbers[q] for q in menu))) for k, menu in rows)
    return {
        "regions": [labels[p] for p in providers],
        "classes": [[k, list(menu), n] for (k, menu), n in sorted(counts.items())],
    }


def keep_set(rows, mode):
    if mode not in MODES:
        raise ValueError("Unrecognized condition")
    result = set()
    for i, region in enumerate(rows["regions"], 1):
        if (
            mode == "all"
            or region != "unknown"
            and {
                "outsideCN": region != "CN",
                "outsideCS": region not in SG,
                "outsideUS": region != "US",
                "us": region == "US",
                "cnsg": region in SG,
            }[mode]
        ):
            result.add(i)
    return result


def expand(g, mode="all", subset="both"):
    mask = keep_set(g, mode)
    return [
        (k, tuple(j for j in menu if j in mask))
        for k, menu, n in g["classes"]
        if subset in (k, "both")
        for _ in range(n)
    ]


@dataclass(frozen=True)
class Assignment:
    choices: tuple[int, ...]  # 0 is unserved
    cover: tuple[int, ...]

    @property
    def total(self):
        return sum(bool(n) for n in self.choices)

    def check(self, rows, c):
        if any(v and v not in m for (_, m), v in zip(rows, self.choices, strict=True)):
            raise ValueError("Unavailable host")
        if any(n > c for j, n in Counter(self.choices).items() if j):
            raise ValueError("Overbooked host")
        k = set(self.cover)
        upper = c * len(k) + sum(any(z not in k for z in m) for _, m in rows)
        if upper != self.total or 0 in k:
            raise ValueError("The schedule and upper bound differ")
        return self

    def part(self, rows, group):
        return sum(k == group and v > 0 for (k, _), v in zip(rows, self.choices, strict=True))


def match(rows, c, priority="C"):
    if type(c) is not int or c < 1 or any(j <= 0 for _, menu in rows for j in menu):
        raise ValueError("Positive capacity and IDs required")
    slots = {}

    def augment(i, seen):
        for host in rows[i][1]:
            if host in seen:
                continue
            seen.add(host)
            occupants = slots.setdefault(host, [])
            if len(occupants) < c:
                occupants.append(i)
                return True
            for k, old in enumerate(occupants):
                if augment(old, seen):
                    occupants[k] = i
                    return True
        return False

    missing = set()
    for i in sorted(range(len(rows)), key=lambda i: rows[i][0] != priority):
        if not augment(i, set()):
            missing.add(i)
    placement = [0] * len(rows)
    for j, occupants in slots.items():
        for i in occupants:
            if placement[i]:
                raise ValueError("One order filled twice")
            placement[i] = j
    # From an unserved client, alternate allowed host and assigned client edges.
    while True:
        scarce = set(chain.from_iterable(rows[i][1] for i in missing))
        new = {i for k in scarce for i in slots[k]} - missing
        if not new:
            break
        missing |= new
    return Assignment(tuple(placement), tuple(sorted(scarce))).check(rows, c)


def bounds(rows, c):
    first = match(rows, c, "C")
    second = match(rows, c, "U")
    maximum = first.total
    if maximum != second.total:
        raise ValueError("Conflicting ceilings")
    high = first.part(rows, "C")
    low = second.part(rows, "C")
    for letter, demand in (("C", high), ("U", maximum - low)):
        alone = match([r for r in rows if r[0] == letter], c)
        if alone.total != demand:
            raise ValueError("Check priority endpoint")
    return [maximum, low, high, maximum - high, maximum - low]


def series(g, mode):
    rows = expand(g, mode)
    limits = [sum(k == label and bool(m) for k, m in rows) for label in ("C", "U")]
    target = sum(limits)
    lo, hi = 0, max(1, target)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if match(rows, mid).total == target:
            hi = mid
        else:
            lo = mid
    return {
        "offered": limits,
        "needed": hi if target else 0,
        "hosts": len(keep_set(g, mode)),
        "bounds": {str(c): bounds(rows, c) for c in CAPS},
    }


def certificate(g, c, mode="all", scope="both", priority="C"):
    rows = expand(g, mode, scope)
    plan = match(rows, c, priority)
    return {
        "capacity": c,
        "mode": mode,
        "scope": scope,
        "first": priority,
        "plan": list(plan.choices),
        "cut": list(plan.cover),
        "summary": [len(rows), c, plan.total, plan.part(rows, "C"), len(plan.cover)],
    }


def summarize(g):
    tables = {mode: series(g, mode) for mode in MODES}
    rows = expand(g)
    solo = [j for _, a in rows if len(a) == 1 for j in a]
    first = tables["all"]["needed"]
    specs = {
        "cFirst": (2,),
        "uFirst": (2, "all", "both", "U"),
        "onlyC": (2, "all", "C"),
        "onlyU": (2, "all", "U"),
        "tight": (first - 1,),
        "full": (first,),
        "withoutCS": (2, "outsideCS"),
        "withoutUS": (2, "outsideUS"),
    }
    selected = {k: certificate(g, *args) for k, args in specs.items()}
    return {
        "tables": tables,
        "single": [len(solo), len(set(solo)), max(Counter(solo).values())],
        "witnesses": selected,
        "certificates": {k: v["summary"] for k, v in selected.items()},
    }


def alternatives(items):
    scenarios = {
        "exact": graph(items, Q(1)),
        "double": graph(items, Q(2)),
        "unpriced": graph(items, None),
        "uptime": graph(items, keep=lambda z: z.reliable),
        "tools": graph(items, keep=lambda z: z.tools),
        "noPromo": graph(items, keep=lambda z: not (z.discount or z.override)),
    }
    return {
        key: {
            mode: [*bounds(expand(g, mode), 2), len(keep_set(g, mode))]
            for mode in ("all", "outsideUS", "outsideCS")
        }
        for key, g in scenarios.items()
    }


def source(root):
    items, _ = batch(root / "open-capital/work", "a")
    g = graph(items)
    return g, {**summarize(g), "alternatives": alternatives(items)}


def run():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    mode.add_argument("--build", type=Path)
    a = p.parse_args()
    if a.build or a.root:
        g, b = source(a.build or a.root)
        if a.build:
            GRAPH.write_text(json.dumps(g, indent=2) + "\n")
            RESULT.write_text(json.dumps(b, indent=2) + "\n")
        elif read(GRAPH) != g or read(RESULT) != b:
            raise ValueError("Incidence graph or solution changed")
    else:
        b = read(RESULT)
        b.pop("alternatives")
        if b != summarize(read(GRAPH)):
            raise ValueError("Recheck cuts")
    print("Six screens, 90 capacity cases and eight explicit schedules and cuts")


if __name__ == "__main__":
    run()
