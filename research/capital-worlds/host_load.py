"""Capacity stress using measured request counts as weights. Exact flows and cut certificates."""

import argparse
import json
from collections import Counter, deque
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

from host_activity import PILOT, load_pages
from host_quotes import CAP, DIR, batch

from data.evidence import read

OUT = DIR / "host-load.json"
MODES = {
    "all": frozenset(),
    "withoutCN": frozenset({"CN"}),
    "withoutCS": frozenset({"CN", "SG"}),
    "withoutUS": frozenset({"US"}),
}


@dataclass(frozen=True)
class Solution:
    value: int
    sent: dict
    subset: set

    def validate(self, demand, supply, links):
        outgoing, incoming = Counter(), Counter()
        for (i, j), q in self.sent.items():
            if (
                i not in demand
                or j not in supply
                or j not in links[i]
                or type(q) is not int
                or q < 0
            ):
                raise ValueError("Invalid transfer")
            outgoing[i] += q
            incoming[j] += q
        if any(outgoing[i] > n for i, n in demand.items()) or any(
            incoming[j] > n for j, n in supply.items()
        ):
            raise ValueError("Capacity violation")
        if not self.subset <= demand.keys():
            raise ValueError("Unknown model")
        receivers = neighbors(links, self.subset)
        limit = sum(demand[i] for i in demand.keys() - self.subset) + sum(
            supply[j] for j in receivers
        )
        if sum(outgoing.values()) != self.value or limit != self.value:
            raise ValueError("Schedule and capacity cut differ")
        return self


def neighbors(links, ids):
    return {j for i in ids for j in links[i]}


def solve(demand, supply, links):
    """Augment residual paths. Return an independently checkable integral solution."""
    if any(type(n) is not int or n < 0 for n in [*demand.values(), *supply.values()]):
        raise ValueError("Finite nonnegative whole loads required")
    source, sink = ("in",), ("out",)
    residual = {source: {}, sink: {}}

    def edge(x, y, n):
        residual.setdefault(x, {})[y] = n
        residual.setdefault(y, {})[x] = 0

    top = sum(demand.values()) + 1
    for i, n in demand.items():
        edge(source, ("m", i), n)
        for j in sorted(links[i]):
            if j not in supply:
                raise ValueError("Missing supply")
            edge(("m", i), ("p", j), top)
    for j, n in supply.items():
        edge(("p", j), sink, n)

    def block(level):
        # Send a blocking flow along shortest paths. Revisit a saturated
        # arc only in a later breadth-first phase.
        remaining = {
            x: [y for y, room in residual[x].items() if room and level.get(y) == level[x] + 1]
            for x in level
        }

        def send(x, qty):
            if x == sink:
                return qty
            while remaining[x]:
                y = remaining[x][-1]
                more = send(y, min(qty, residual[x][y]))
                if more:
                    residual[x][y] -= more
                    residual[y][x] += more
                    if not residual[x][y]:
                        remaining[x].pop()
                    return more
                remaining[x].pop()
            return 0

        total = 0
        while more := send(source, top):
            total += more
        if total <= 0:
            raise ArithmeticError("Empty residual phase")
        return total

    value = 0
    while True:
        path = {source: 0}
        q = deque([source])
        while q:
            x = q.popleft()
            for y, room in residual[x].items():
                if room and y not in path:
                    path[y] = path[x] + 1
                    q.append(y)
        if sink not in path:
            break
        value += block(path)
    subset = {i for i in demand if ("m", i) in path}
    schedule = {
        (i, j): residual[("p", j)][("m", i)]
        for i in demand
        for j in links[i]
        if residual[("p", j)][("m", i)]
    }
    return Solution(value, schedule, subset).validate(demand, supply, links)


def multiple(demand, supply, links):
    """Least common expansion on remaining providers with positive recorded loads.

    Integer base counts. This part is divisible, certified in a replicated economy.
    """
    demand = {i: n for i, n in demand.items() if n and any(supply[j] for j in links[i])}
    factor = Q(0)
    tight = (0, 0, 0, 0)
    steps = 0
    while True:
        steps += 1
        d = {i: n * factor.denominator for i, n in demand.items()}
        s = {j: n * factor.numerator for j, n in supply.items()}
        check = solve(d, s, links)
        if check.value == sum(d.values()):
            return factor, tight, steps
        rows = check.subset
        hosts = neighbors(links, rows)
        needed = sum(demand[i] for i in rows)
        available = sum(supply[j] for j in hosts)
        next_factor = Q(needed, available)
        if next_factor <= factor:
            raise ArithmeticError("No strict improvement on a violated cut")
        tight = (len(rows), sum(supply[j] > 0 for j in hosts), needed, available)
        factor = next_factor


@dataclass
class Market:
    entries: dict
    menu: dict
    countries: dict

    def screen(self, mode):
        stop = MODES[mode]
        accepted = {
            j for j, place in self.countries.items() if not stop or place and place not in stop
        }
        links = {i: js & accepted for i, js in self.menu.items()}
        supply = {j: 0 for j in accepted}
        demand = dict.fromkeys(self.menu, 0)
        for (i, j), z in self.entries.items():
            if j not in self.menu[i] or z < 0:
                raise ValueError("Invalid observation")
            demand[i] += z
            if j in accepted:
                supply[j] += z
        return demand, supply, links


def market(items, tables, scope="C", cap=CAP, drop=(), keep=lambda o: True):
    entries = Counter()
    menu = {}
    nations = {}
    for x in items:
        if x.group != scope and scope != "all" or x.slug in drop:
            continue
        menu[x.slug] = set()
        table = tables[x.slug][1]
        for z in x.eligible(cap):
            if not keep(z):
                continue
            menu[x.slug].add(z.name)
            nations[z.name] = z.country
            stats = table.get(z.key)
            entries[x.slug, z.name] += stats.requests or 0 if stats else 0
    return Market(dict(entries), menu, nations)


def stress(m, mode):
    d, s, g = m.screen(mode)
    top = sum(d.values())
    reach = [i for i in d if any(s[j] for j in g[i])]
    absolute = sum(d[i] for i in reach)
    permanent = sum(d[i] for i in d if not g[i])
    two = solve(d, {j: 2 * n for j, n in s.items()}, g)
    receivers = neighbors(g, two.subset)
    spent = sum(s[j] for j in receivers)
    local = sum(d[i] for i in two.subset)
    factor, tight, steps = multiple(d, s, g)
    if not sum(s.values()) <= two.value <= absolute <= top - permanent:
        raise ValueError("Invalid encounter")
    return {
        "active": sum(n > 0 for n in d.values()),
        "demand": top,
        "kept": sum(s.values()),
        "noOptions": [sum(d[i] > 0 for i in d if not g[i]), permanent],
        "reachable": absolute,
        "atDouble": two.value,
        "cut": [len(two.subset), len(receivers), local, spent],
        "minFactor": str(factor),
        "factorCut": list(tight),
        "iterations": steps,
    }


def sweep(m):
    result = {key: stress(m, key) for key in MODES}
    if result["all"]["demand"] != result["all"]["kept"]:
        raise ValueError("Unchanged market must balance")
    return result


def predict(s):
    us = s["withoutUS"]
    n, qty = us["noOptions"]
    total = us["demand"]
    return [
        2 * (total - us["kept"]) > total,
        qty * us["active"] < n * total,
        4 * us["atDouble"] < 3 * us["reachable"],
    ]


def summarize(items, tables, stats):
    nonpilot = market(items, tables, drop={PILOT})
    primary = sweep(nonpilot)
    tests = predict(primary)
    panels = {}
    for group in ("C", "U", "all"):
        panels[group] = {
            str(f): sweep(market(items, tables, group, f)) for f in (Q(1), CAP, Q(2), Q(4), None)
        }
    # Selected subsamples rebase current volumes after removing providers or authors.
    robustness = {}
    for label, check in (
        ("recent", lambda z: z.reliable),
        ("standard", lambda z: not (z.discount or z.override)),
    ):
        robustness[label] = sweep(market(items, tables, keep=check))
    for omit in sorted({x.author for x in items if x.group == "C"}):
        sample = market(items, tables, drop={x.slug for x in items if x.author == omit})
        robustness["omit-" + omit] = sweep(sample)
    cert = {}
    for label, summary in [
        ("forecast", primary),
        ("C", panels["C"]["5/4"]),
        ("U", panels["U"]["5/4"]),
        ("paid", panels["C"]["None"]),
        ("pool", panels["all"]["5/4"]),
    ]:
        for country in ("US", "CS"):
            a = summary["without" + country]
            cert[label + country] = [
                a["demand"],
                a["kept"],
                *a["noOptions"],
                a["reachable"],
                a["atDouble"],
                *a["cut"],
                *a["factorCut"],
            ]
    return {
        "pages": stats,
        "forecast": primary,
        "calls": tests,
        "basket": panels,
        "checks": robustness,
        "certificates": cert,
    }


def validate(data):
    primary = data["forecast"]
    if predict(primary) != data["calls"]:
        raise ValueError("Forecast definitions differ")
    groups = [
        primary,
        *(v for tab in data["basket"].values() for v in tab.values()),
        *data["checks"].values(),
    ]
    count = 0
    for scenario in groups:
        for a in scenario.values():
            n = a["demand"]
            z = a["reachable"]
            _, _, x, y = a["cut"]
            _, _, v, w = a["factorCut"]
            if (
                n - x + 2 * y != a["atDouble"]
                or not a["kept"] <= a["atDouble"] <= z <= n - a["noOptions"][1]
            ):
                raise ValueError("Invalid bound")
            if Q(a["minFactor"]) != (Q(v, w) if w else 0):
                raise ValueError("Invalid multiplier")
            count += 1
    return count


def material(root):
    items, _ = batch(root, "a")
    tables, stats = load_pages(root, "a", items)
    return summarize(items, tables, stats)


def run():
    p = argparse.ArgumentParser(description=__doc__)
    flags = p.add_mutually_exclusive_group(required=True)
    flags.add_argument("--build", type=Path)
    flags.add_argument("--root", type=Path)
    flags.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.build or args.root:
        result = material((args.build or args.root) / "open-capital/work")
        if args.build:
            OUT.write_text(json.dumps(result, indent=2) + "\n")
        elif result != read(OUT):
            raise ValueError("Weighted load changed")
    else:
        result = read(OUT)
    print(f"{validate(result)} weighted markets, {sum(result['calls'])}/3 first comparisons")


if __name__ == "__main__":
    run()
