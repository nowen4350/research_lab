"""Trace a software change through reports, scenarios and candidate suppliers.

Routes preserve the evidence class of each step. No transitive sourcing claim.
"""

import argparse
import json
from fractions import Fraction as F
from math import ceil, floor, isfinite
from pathlib import Path

from inputmap import benchmark, overlap
from product_graph import Edge, records, walk

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
START = "work:accepted change"


def sectors(db):
    """Economic direction follows an input upstream, stopping at direct flows."""
    for series, industry, commodity, value, total in db.execute("""
        SELECT series, industry, input_code, amount,
               sum(amount) OVER (PARTITION BY series,input_code)
        FROM base.flows
        WHERE amount>0 AND series IN ('purchases','supply')
        ORDER BY series,industry,input_code
    """).fetchall():
        i, c = f"industry:{industry}", f"commodity:{commodity}"
        if series == "purchases":
            yield Edge(i, "uses_US_2017", c, "bea_use"), value
        else:
            yield Edge(c, "candidate_industry_US_2017", i, "bea_supply"), F(value) / F(total)


def graph(root=None):
    graph_edges, sources = records(kit=True, centers=True)
    cloud = read(HERE / "cloudchain.json")
    if sources.keys() & cloud["sources"].keys():
        raise ValueError("Ambiguous cloud source")
    graph_edges.extend(Edge(*r) for r in cloud["edges"])
    sources.update(cloud["sources"])
    extra = read(HERE / "workpaths.json")
    if extra["sources"].keys() & sources.keys():
        raise ValueError("Ambiguous source")
    sources.update(extra["sources"])
    for start, relation, end, ref in extra["edges"]:
        if not sources.get(ref) or start == end or not relation:
            raise ValueError("Unreferenced or invalid relationship")
        graph_edges.append(Edge(start, relation, end, ref))
    weights = {}
    if root:
        graph_edges = [
            e
            for e in graph_edges
            if e.kind not in {"purchased_category_US_2017", "largest_industry_share_US_2017"}
        ]
        with benchmark(root) as db:
            weights = dict(sectors(db))
            graph_edges.extend(weights)
    if not all(sources.get(e.source) for e in graph_edges) or len(graph_edges) != len(
        set(graph_edges)
    ):
        raise ValueError("Duplicate path record or missing source")
    return graph_edges, sources, weights


def route(edges, start, target, depth):
    """One shortest directed route. Ties follow the supplied record order."""
    if start == target or depth < 1:
        raise ValueError("Choose two different nodes and a positive depth")
    # walk emits breadth-first edges with each node expanded at most once.
    path = {start: []}
    for _, edge in walk(edges, start, depth):
        if edge.end in path:
            continue
        path[edge.end] = [*path[edge.start], edge]
        if edge.end == target:
            return path[target]
    raise ValueError(f"No directed route within {depth} steps. Unknown relationship.")


def compare(hours0, hours1, volume, watts):
    """Hour allocation only. Total household consumption is an independent outcome."""
    if not all(isfinite(x) and x > 0 for x in (hours0, hours1, volume)) or not (
        isfinite(watts) and watts >= 0
    ):
        raise ValueError("Positive hours and volume required")
    scale = volume * hours1 / hours0
    return dict(
        labor_ratio=scale,
        volume_for_equal_hours=hours0 / hours1,
        break_even_extra_wh_per_new_change=watts * (hours0 / volume - hours1),
    )


def effects(scenario):
    """Outward bounds on separate illustrative quantities. No meter or meal imputation."""
    time = read(HERE / "taskinputs.json")["logging_change"]["if_mean_covers_all_starters"]
    wheat = F(str(read(HERE / "workerfood.json")["person_day"]["wheat_oz"]))
    low, high = map(lambda x: F(str(x)), time["with_over_without"])
    minutes = list(map(lambda x: F(str(x)), time["saved_min"]))
    volume = F(str(scenario["volume_factor"]))
    power = scenario["avoidable_workstation_W"]
    day = scenario["allocated_hours_per_person_day"]

    def enclose(x, y):
        return [floor(x * 100000) / 100000, ceil(y * 100000) / 100000]

    return dict(
        hours_ratio_at_volume=enclose(low * volume, high * volume),
        volume_for_equal_hours=enclose(1 / high, 1 / low),
        allocated_wheat_oz_per_pass_difference=enclose(*(m * wheat / (day * 60) for m in minutes)),
        break_even_extra_wh_per_pass_at_fixed_volume=enclose(*(m * power / 60 for m in minutes)),
    )


def check(root=None):
    edges, _, weights = graph(root)
    shared = read(HERE / "workpaths.json")
    if effects(shared["scenario"]) != shared["calculation"]:
        raise ValueError("Physical illustration changed")
    for target in shared["targets"]:
        route(edges, START, target, 12)
    if root:
        for key, record in read(HERE / "workpaths-files.json").items():
            anchors(archived(root / "workpaths/v1", key, record), record, compact=True)
        bea = read(HERE / "inputmap.json")["benchmark"]
        totals = {}
        for edge, weight in weights.items():
            if edge.source == "bea_supply":
                totals[edge.start] = totals.get(edge.start, 0) + weight
        if len(totals) != 399 or set(totals.values()) != {1}:
            raise ValueError("Incomplete national shares")
        for code, record in bea["supply"].items():
            same = Edge(
                "commodity:" + code,
                "candidate_industry_US_2017",
                "industry:" + record["largest"],
                "bea_supply",
            )
            if weights[same] != F(record["largest_m"], record["total_m"]):
                raise ValueError("Supply share differs from benchmark")
        for kind, series in [
            ("uses_US_2017", "purchases"),
            ("candidate_industry_US_2017", "supply"),
        ]:
            if (
                sum(e.kind == kind for e in edges)
                != bea["cells_positive_zero_negative_blank"][series][1]
            ):
                raise ValueError(f"Unexpected number of {kind} edges")
        route(edges, START, "commodity:221100", 6)
    print(f"{len(shared['targets'])} targets, {len(edges)} links loaded")


def describe(edge, sources, weights, group=None):
    row = dict(start=edge.start, relation=edge.kind, end=edge.end, source=sources[edge.source])
    if edge.source == "bea_supply":
        share = weights[edge]
        row["domestic_output_value_share"] = float(share)
        if group is not None:
            row["share_in_hypothetical_group"] = list(map(float, overlap(share, group)))
    elif edge.source == "bea_use":
        row["industry_purchase_usd_m"] = weights[edge]
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--root", type=Path, help="Add direct US benchmark flows from .local/collections"
    )
    p.add_argument("--start", default=START)
    p.add_argument("--group", type=F, help="Fraction of recorded supply for each separate bound")
    p.add_argument("--to", help="Trace one shortest route to an exact node")
    p.add_argument("--check", action="store_true")
    p.add_argument("--hours", nargs=2, type=float, metavar=("WITHOUT", "WITH"))
    p.add_argument("--volume", type=float, default=1.0)
    p.add_argument("--watts", type=float, help="Avoidable workstation power, assumed constant")
    p.add_argument("--hops", type=int, choices=range(1, 13), default=8)
    args = p.parse_args()
    if args.group is not None and (not args.root or not 0 < args.group <= 1):
        p.error("Use --group in (0,1] with --root")
    if args.hours:
        if args.watts is None:
            p.error("Supply --watts for the switch in electricity use")
        print(json.dumps(compare(*args.hours, args.volume, args.watts), indent=2))
        return
    if args.watts is not None or args.volume != 1:
        p.error("--watts and --volume need --hours")
    if args.check:
        check(args.root)
        return
    edges, sources, weights = graph(args.root)
    if args.to:
        try:
            rows = route(edges, args.start, args.to, args.hops)
        except ValueError as exc:
            p.error(str(exc))
    else:
        rows = [e for _, e in walk(edges, args.start, 1)]
        if not rows:
            p.error("No outgoing links")
    print(
        json.dumps(
            dict(
                caution="Output shares are marginal. Do not multiply them or infer a transaction.",
                open_questions=read(HERE / "cloudchain.json")["unresolved"]
                if any(e.source.startswith("cc_") for e in rows)
                else [],
                links=[describe(e, sources, weights, args.group) for e in rows],
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
