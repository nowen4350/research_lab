"""Bind the LYRIQ graph to six month-end production calls under explicit bridges."""

import json
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from pathlib import Path

from magnet_market import Lot, Plant

HERE = Path(__file__).resolve().parent
RWD, AWD = "design:SGMXT00.0006", "design:SGMXT00.0017"
MODEL = "program:LYRIQ"
MODES = ("clear", "profile", "delay", "stop")
ACTIONS = ("skip", "standard", "rush")
SLIPS = {"timely": 0, "slip": 3, "fail": None}
DEADLINES = tuple(date(2025, m, d) for m, d in enumerate([30, 31, 30, 31, 31, 30], 4))


def read(name):
    return json.loads((HERE / name).read_text())


@dataclass(frozen=True)
class Case:
    tasks: int
    normal: tuple[int, ...]
    pulls: dict[str, tuple[int, ...]]
    ratios: dict[str, tuple[Fraction, ...]]
    licensed: frozenset[str]
    gates: dict[str, str]

    def documented_increment(self):
        """Admit only dated, program-qualified, additional commercial commitments."""
        if not self.gates or "review quantity" in self.gates.values():
            raise ValueError("Recheck named commercial schedule and size")
        return 0


def calendar(quarters):
    """Even within a quarter, earliest months receive the remainder."""
    if len(quarters) != 2 or any(type(q) is not int or q < 0 for q in quarters):
        raise ValueError("Need Q2 and Q3 counts")
    return tuple(q // 3 + int(i < q % 3) for q in quarters for i in range(3))


def compile_case(graph, documents, design=RWD):
    """Counts apply ONLY on configuration edges. Dates of evidence constrain claims."""
    edges = graph["edges"]
    as_of = date.fromisoformat(graph["as_of"])
    if not edges or len({tuple(e) for e in edges}) != len(edges):
        raise ValueError("Missing or repeated edge")
    for source, kind, target, doc, *qty in edges:
        if source == target or doc not in documents:
            raise ValueError("Unsupported relationship")
        if kind == "configured_with":
            if (
                not target.startswith("motor:PM ")
                or len(qty) != 1
                or type(qty[0]) is not int
                or qty[0] <= 0
            ):
                raise ValueError("Expected explicit permanent magnet motor count")
        elif qty:
            raise ValueError("No additive quantity on this relationship")
        if date.fromisoformat(documents[doc]["date"]) > as_of:
            raise ValueError("Edge after evidence cutoff")

    def targets(node, kind, by=as_of):
        return {
            e[2]
            for e in edges
            if e[:2] == [node, kind] and date.fromisoformat(documents[e[3]]["date"]) <= by
        }

    def unique(node, kind, by=as_of):
        (target,) = targets(node, kind, by)
        return target

    decision = date.fromisoformat(documents["mofcom_en.html"]["date"])
    company = unique(MODEL, "marketed_by", decision)
    if (
        not decision <= DEADLINES[0]
        or unique(design, "covers", decision) != MODEL
        or unique(MODEL, "us_delivery_series") != "flow:US LYRIQ deliveries"
    ):
        raise ValueError("No matched program")
    counts = [e for e in edges if e[:2] == [design, "configured_with"]]
    if not counts or len(counts) != len(targets(design, "configured_with", decision)):
        raise ValueError("Unresolved motor recipe at commitment")
    tariff = unique("flow:China to US", "classified_as")
    if tariff != "HTS:8505110070" or unique(tariff, "covers") != "product:sintered NdFeB":
        raise ValueError("Import category changed")
    # Evidence screen, not a forecast of absence. A trial, a precursor delivery or a
    # customer-level qualification cannot supply a scheduled extra program lot.
    gates = {}
    for plant, kind, program, *_ in edges:
        if (kind, program) != ("intended_for", MODEL):
            continue
        required = [("reported_qualification_for", company), ("bookable_increment_for", design)]
        gates[plant] = next(
            (
                kind
                for kind, target in required
                if target not in targets(plant, kind, DEADLINES[-1])
            ),
            "review quantity",
        )
    pulls = {y: calendar(graph["us_deliveries"][y]) for y in ("2024", "2025")}
    ratios = {}
    for metric, (old, new) in graph["imports"].items():
        if (
            len(old) != len(DEADLINES)
            or len(new) != len(old)
            or any(type(n) is not int for n in old + new)
            or min(old) <= 0
            or min(new) < 0
        ):
            raise ValueError("Incomplete monthly comparison")
        ratios[metric] = tuple(min(Fraction(y, x), 1) for x, y in zip(old, new, strict=True))
    licensed = frozenset(targets("rule:18", "license_required", decision))
    if not licensed:
        raise ValueError("No dated rule")
    case = Case(sum(e[4] for e in counts), pulls["2024"], pulls, ratios, licensed, gates)
    case.documented_increment()
    return case


@dataclass(frozen=True)
class Bridge:
    """Counterfactual terms in complete vehicle bundles and line operations."""

    product: str = "product:Dy-containing NdFeB"
    metric: str = "kg"
    tasks: int = 1000
    a_stock: int = 0
    protected_a: int = 0
    b_stock: int = 0
    b_calls: int = 600
    b_tasks: int = 2
    b_ready: int | None = 1
    a_ready: tuple[int | None, ...] = (None, 3, 1)
    a_slots: int = 2500
    smooth: bool = False


def releases(case, bridge, route, schedule):
    """A shared shock. Each schedule is an incumbent commitment, never the backup."""
    if bridge.product not in case.licensed | {"hypothetical outside scope"}:
        raise ValueError("Unresolved controlled item")
    if route not in MODES:
        raise ValueError("Unknown route")
    if route == "clear" or (route != "stop" and bridge.product not in case.licensed):
        return schedule
    if route == "profile":
        # Elasticity-one stress on counts of complete matching bundles. Never divide kg by motors.
        amounts = tuple(
            int(n * r) for n, r in zip(schedule, case.ratios[bridge.metric], strict=True)
        )
        if bridge.smooth:
            q, r = divmod(sum(amounts), len(amounts))
            return tuple(q + (m < r) for m in range(len(amounts)))
        return amounts
    if route == "delay":
        return (0, 0, 0) + schedule[:-3]
    return (0,) * len(schedule)


def market(case, bridge=Bridge()):
    """At bidding, only the signal and a common conditional forecast are available."""
    n = len(DEADLINES)
    lot = Lot(bridge.tasks, case.tasks, bridge.b_tasks, bridge.a_ready, bridge.b_ready)
    demand_b = (bridge.b_calls,) * n
    if type(bridge.protected_a) is not int or bridge.protected_a < 0:
        raise ValueError("Invalid protected supply")
    # Split the SAME prior commitments. The unaffected portion never consumes
    # the new finishing campaign and never adds to the clear schedule.
    secure = tuple(min(k, bridge.protected_a) for k in case.normal)
    exposed = tuple(k - x for k, x in zip(case.normal, secure, strict=True))
    book = {}
    for s in MODES:
        flow = releases(case, bridge, s, exposed)
        a_flow = tuple(x + y for x, y in zip(secure, flow, strict=True))
        b = Plant(releases(case, bridge, s, demand_b), demand_b, demand_b, bridge.b_stock)
        group = {}
        for label, pull in case.pulls.items():
            a = Plant(a_flow, pull, (bridge.a_slots,) * n, bridge.a_stock)
            for kind, slip in SLIPS.items():
                group[f"{label}/{kind}"] = lot.runs(a, b, slip)
        book[s] = group
    return book
