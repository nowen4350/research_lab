"""Capacitated, preemptive production with dated releases, deadlines and eligible sites.

All capacities and flows are in metric tonnes. A proportional service frontier
is certified by both a feasible flow and a cut. No optimizing library is needed
for replay. The separate scientific exercise checks against an independent LP.
"""

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date
from math import fsum, isfinite

EPS = 1e-8
ATOL = 2e-5  # tonnes


@dataclass(frozen=True, slots=True)
class Lot:
    start: date
    end: date
    plants: tuple[str, ...]
    demand: float

    def __post_init__(self):
        if (
            not isfinite(self.demand)
            or self.demand <= 0
            or self.start >= self.end
            or len(set(self.plants)) != len(self.plants)
        ):
            raise ValueError("Invalid lot")


@dataclass(frozen=True, slots=True)
class Rate:
    plant: str
    start: date
    end: date
    per_day: float

    def __post_init__(self):
        if self.start >= self.end or not isfinite(self.per_day) or self.per_day < 0:
            raise ValueError("Invalid production segment")


@dataclass(frozen=True, slots=True)
class Instance:
    lots: tuple
    slots: tuple
    # Each entry lists the eligible site-time indices for one lot.
    adjacency: tuple
    caps: tuple


def compress(lots, rates):
    """Half-open windows. Pool only identical neighborhoods. Never duplicate plant capacity."""
    totals = defaultdict(float)
    days = set()
    for lot in lots:
        totals[lot.start, lot.end, tuple(sorted(lot.plants))] += lot.demand
        days.update((lot.start, lot.end))
    if not totals:
        raise ValueError("Empty production problem")
    jobs = tuple(Lot(*key, v) for key, v in sorted(totals.items()))
    slots = []
    caps = []
    for site in sorted(rates, key=lambda a: (a.plant, a.start)):
        if slots and slots[-1][0] == site.plant and site.start < slots[-1][2]:
            raise ValueError("Overlapping site budgets")
        limits = [site.start, *sorted(d for d in days if site.start < d < site.end), site.end]
        for a, b in zip(limits[:-1], limits[1:], strict=True):
            slots.append((site.plant, a, b))
            caps.append(site.per_day * (b - a).days)
    links = tuple(
        tuple(
            j
            for j, (s, a, b) in enumerate(slots)
            if s in lot.plants and a >= lot.start and b <= lot.end and caps[j] > 0
        )
        for lot in jobs
    )
    used = sorted({j for adj in links for j in adj})
    order = {j: k for k, j in enumerate(used)}
    return Instance(
        jobs,
        tuple(slots[j] for j in used),
        tuple(tuple(order[j] for j in adj) for adj in links),
        tuple(caps[j] for j in used),
    )


@dataclass(slots=True)
class Edge:
    target: int
    room: float
    rev: int


class Network:
    """Dinic with explicit reverse arcs, followed by an independent balance check."""

    def __init__(self, n):
        self.adj = [[] for _ in range(n)]

    def add(self, u, v, cap):
        e = Edge(v, cap, len(self.adj[v]))
        self.adj[v].append(Edge(u, 0.0, len(self.adj[u])))
        self.adj[u].append(e)
        return e

    def sent(self, e):
        return self.adj[e.target][e.rev].room

    def levels(self):
        depth = [-1] * len(self.adj)
        depth[0] = 0
        queue = deque([0])
        while queue:
            u = queue.popleft()
            for e in self.adj[u]:
                if e.room > EPS and depth[e.target] < 0:
                    depth[e.target] = depth[u] + 1
                    queue.append(e.target)
        return depth

    def push(self, depth, pos, u, limit):
        if u == len(self.adj) - 1:
            return limit
        while pos[u] < len(self.adj[u]):
            e = self.adj[u][pos[u]]
            if depth[e.target] == depth[u] + 1 and e.room > EPS:
                moved = self.push(depth, pos, e.target, min(limit, e.room))
                if moved > EPS:
                    e.room -= moved
                    self.adj[e.target][e.rev].room += moved
                    return moved
            pos[u] += 1
        return 0.0

    def augment(self):
        while True:
            depth = self.levels()
            if depth[-1] < 0:
                return depth
            pos = [0] * len(depth)
            while self.push(depth, pos, 0, float("inf")) > EPS:
                pass


@dataclass(slots=True)
class Flow:
    served: float
    bottleneck: tuple
    capacity: float
    mass: float
    error: float
    by_plant: dict


def cut(problem, ids):
    neighborhood = {j for i in ids for j in problem.adjacency[i]}
    capacity = fsum(problem.caps[j] for j in sorted(neighborhood))
    mass = fsum(problem.lots[i].demand for i in ids)
    return capacity, mass


def allocate(problem, rate=1.0):
    if not isfinite(rate) or rate < 0:
        raise ValueError("Invalid exercise rate")
    jobs = len(problem.lots)
    sink = jobs + 1 + len(problem.slots)
    graph = Network(sink + 1)
    upper = 1 + fsum(q.demand * rate for q in problem.lots)
    give = [graph.add(0, 1 + i, q.demand * rate) for i, q in enumerate(problem.lots)]
    take = [graph.add(1 + jobs + j, sink, c) for j, c in enumerate(problem.caps)]
    links = [
        (i, j, graph.add(1 + i, 1 + jobs + j, upper))
        for i, adj in enumerate(problem.adjacency)
        for j in adj
    ]
    depth = graph.augment()
    # Primal feasibility from arc values. Do not rely on a solver return code.
    used = [0.0] * len(take)
    service = [0.0] * jobs
    for i, j, e in links:
        amount = graph.sent(e)
        if amount < -EPS:
            raise ArithmeticError("Negative production")
        used[j] += amount
        service[i] += amount
    err = 0.0
    for i, target in enumerate(problem.lots):
        err = max(err, service[i] - rate * target.demand, abs(graph.sent(give[i]) - service[i]))
    by_plant = defaultdict(float)
    for j, capacity in enumerate(problem.caps):
        err = max(err, used[j] - capacity, abs(graph.sent(take[j]) - used[j]))
        by_plant[problem.slots[j][0]] += used[j]
    served = fsum(service)
    binding = tuple(i for i in range(jobs) if depth[1 + i] >= 0)
    cap, demand = cut(problem, binding)
    dual = cap + rate * (fsum(x.demand for x in problem.lots) - demand)
    err = max(err, abs(served - dual), abs(served - fsum(used)))
    if err > ATOL:
        raise ArithmeticError(("Primal or dual check failed", err))
    return Flow(served, binding, cap, demand, err, dict(by_plant))


def frontier(problem):
    """Largest common service ratio, with no truncation at 1.

    Any set of jobs B bounds the ratio by available capacity in its
    neighborhood divided by demand(B). A failed trial at a candidate ratio
    yields a strictly tighter set via the source side of the minimum cut.
    Stop only at a verified witness attaining that upper bound.
    """
    bottleneck = tuple(range(len(problem.lots)))
    cap, demand = cut(problem, bottleneck)
    total = demand
    ratio = cap / demand
    for step in range(len(problem.lots) + 2):
        result = allocate(problem, ratio)
        gap = abs(result.served - ratio * total)
        if gap <= ATOL:
            return {
                "ratio": ratio,
                "flow": result,
                "binding": bottleneck,
                "steps": step + 1,
                "cut_t": cap,
                "cut_demand_t": demand,
                "gap": gap,
            }
        if not result.mass or result.capacity >= ratio * result.mass:
            raise ArithmeticError("No separating capacity cut")
        bottleneck = result.bottleneck
        cap, demand = result.capacity, result.mass
        ratio = cap / demand
    raise ArithmeticError("Uncertified service frontier")


def summarize(lots, rates, probes=(0.09, 1)):
    problem = compress(lots, rates)
    demand = fsum(q.demand for q in problem.lots)
    opt = frontier(problem)
    ratio = opt["ratio"]
    isolated = [
        fsum(problem.caps[j] for j in allowed) / q.demand
        for q, allowed in zip(lots, individual_slots(lots, problem), strict=True)
    ]
    bound = [problem.lots[i] for i in opt["binding"]]

    def rollup(d):
        return {k: round(v, 4) for k, v in sorted(d.items())}

    report = {
        "jobs": len(lots),
        "compressed_jobs": len(problem.lots),
        "segments": len(problem.slots),
        "t": round(demand, 4),
        "single_fail": sum(v < 1 - 1e-10 for v in isolated),
        "worst_single_ratio": round(min(isolated), 9),
        "earliest": min(q.start for q in lots).isoformat(),
        "end_exclusive": max(q.end for q in lots).isoformat(),
        "common_ratio": round(ratio, 9),
        "required_budget_multiple": round(1 / ratio, 9) if ratio else None,
        "max_uniform_t": round(min(1, ratio) * demand, 4),
        "certificate": {
            "binding_groups": len(bound),
            "plants": sorted({site for q in bound for site in q.plants}),
            "first": min(q.start for q in bound).isoformat(),
            "end_exclusive": max(q.end for q in bound).isoformat(),
            "capacity_t": round(opt["cut_t"], 4),
            "demand_t": round(opt["cut_demand_t"], 4),
            "iterations": opt["steps"],
            "at_frontier_t": rollup(opt["flow"].by_plant),
        },
    }
    error = max(opt["flow"].error, opt["gap"])
    for f in probes:
        result = allocate(problem, f)
        error = max(error, result.error)
        report[f"call_{f:g}"] = {
            "covered_t": round(result.served, 4),
            "gap_t": round(max(0.0, demand * f - result.served), 4),
            "covered_by_site_t": rollup(result.by_plant),
            "cut_demand_t": round(result.mass, 4),
            "cut_capacity_t": round(result.capacity, 4),
        }
    report["max_check_error_t"] = round(error, 10)
    return report


def individual_slots(lots, problem):
    by_key = {
        (q.start, q.end, q.plants): adj
        for q, adj in zip(problem.lots, problem.adjacency, strict=True)
    }
    for q in lots:
        yield by_key[q.start, q.end, tuple(sorted(q.plants))]
