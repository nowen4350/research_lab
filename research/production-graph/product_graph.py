"""Walk explicit records in either direction. Never derive a supplier from a path."""

import argparse
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import NamedTuple

from owner_periods import read_periods
from pypdf import PdfReader
from treasury_inputs import HERE, file_digest, source_lock

from data import marts
from data.collections import cache

POPPY_SHA = "3d00e588ece6919d860861da74e6d6493d1c3ff92793752dab7a0957ac0e21fa"
SCHEMATIC_SHA = "dab698578c1b75bdf72a5ade4bada2d9f5a5da54f37737e1f41b0b2c59b9ce8a"
PAGE_SHA = "da4e39178130d1915f193c76c32de6b53757977346c0645c7e21317eacf925bf"
PCB = "class:printed circuit board"
BRIDGES = {
    "Copper; primary; at refinery": "material:copper",
    "Printed wiring board; through-hole mounted; Pb free": PCB,
    "Printed wiring board; surface mounted; Pb free; at plant": PCB,
    "Printed wiring board; power supply unit desktop PC, Pb free; at plant": PCB,
}


class Edge(NamedTuple):
    start: str
    kind: str
    end: str
    source: str
    count: int | None = None
    after: str | None = None
    before: str | None = None


def records(on=None, *, kit=False, centers=False):
    """With an as-of date return only relationships with an explicit open interval."""
    d = json.loads((HERE / "graph.json").read_bytes())
    edges = [Edge(*x) for x in d["edges"]]
    sources = d["sources"]
    extra_files = []
    if kit:
        extra_files.append(HERE / "robot-parts.json")
    if centers:
        extra_files.append(HERE.parent / "data-centers" / "components.json")
    for path in extra_files:
        if on is not None:
            raise ValueError("The component sheet has no ownership intervals")
        extra = json.loads(path.read_bytes())
        if sources.keys() & extra["sources"].keys():
            raise ValueError("Duplicate source key")
        sources.update(extra["sources"])
        edges.extend(Edge(*row) for row in extra["edges"])
    if on is not None:
        edges = []
    for row in read_periods():
        start, end = row["opening"], row["closing"]
        if on is None or date.fromisoformat(start) < on < date.fromisoformat(end):
            edges.append(
                Edge(
                    "company:" + row["company"],
                    row["relation"],
                    "group:" + row["group"],
                    "ownership",
                    after=start,
                    before=end,
                )
            )
    if (not edges and on is None) or len(set(edges)) != len(edges):
        raise ValueError("Missing or duplicate edge")
    for e in edges:
        if e.start == e.end or not e.kind or not sources.get(e.source):
            raise ValueError("Missing endpoint or reference")
        if e.count is not None and (e.count <= 0 or e.kind not in ("configured_with", "specifies")):
            raise ValueError("Only explicit configuration and specification counts are additive")
    return edges, sources


def inventory(root):
    with marts.connect() as db:
        cache.attach(db, root / "source-cache", source_lock("uslci"))
        rows = db.execute((HERE / "inventory.sql").read_text()).fetchall()
    edges = set()
    for flow, process, label, consumed in rows:
        if consumed:
            edges.add(Edge(process, "records_input", flow, "inventory"))
        else:
            edges.add(Edge(flow, "candidate_process", process, "inventory"))
        if label in BRIDGES:
            edges.add(Edge(flow, "classified_as", BRIDGES[label], "inventory"))
    if not edges:
        raise ValueError("Empty inventory")
    return sorted(edges)


def walk(edges, start, depth, reverse=False):
    """Breadth-first traversal. Preserve each edge once even through a cycle."""
    adj = defaultdict(list)
    for edge in edges:
        adj[edge.end if reverse else edge.start].append(edge)
    seen = set()
    current = {start}
    for distance in range(1, depth + 1):
        following = set()
        for node in sorted(current - seen):
            seen.add(node)
            for e in adj[node]:
                yield distance, e
                following.add(e.start if reverse else e.end)
        current = following


def slots(config):
    groups, motors = config["motorgroups"], config["motors"]
    by_region = defaultdict(Counter)
    visited = set()

    def expand(key, region, path):
        if key in path:
            raise ValueError("Motor group cycle")
        if key in motors:
            if key in visited:
                raise ValueError("Duplicated motor position")
            visited.add(key)
            by_region[region][motors[key]["type"]] += 1
        else:
            for child in groups[key]:
                expand(child, region, path | {key})

    for controller in config["controllers"].values():
        for group in controller["attached_motors"]:
            expand(group, group, set())
    if set(motors) != visited or not visited:
        raise ValueError("Unassigned or missing motor")
    return dict(by_region)


def designs(folder, edges, sources):
    poppy = folder / "poppy.json"
    page = folder / "roarm.html"
    schematic = folder / "evidence" / "driver.pdf"
    for path, expected in [(poppy, POPPY_SHA), (page, PAGE_SHA), (schematic, SCHEMATIC_SHA)]:
        if file_digest(path) != expected:
            raise ValueError(f"Changed design source {path.name}")
    groups = slots(json.loads(poppy.read_bytes()))
    counts = sum(groups.values(), Counter())
    declared = {e.end.removeprefix("part:"): e.count for e in edges if e.source == "poppy"}
    if declared != counts:
        raise ValueError("Configuration no longer supports the component counts")
    mx = sum(
        e.count * counts[e.start.removeprefix("part:")]
        for e in edges
        if e.end == "controller:Cortex-M3"
    )
    text = PdfReader(schematic).pages[0].extract_text()
    parts = [e.end.removeprefix("part:") for e in edges if e.kind == "schematic_lists"]
    if (
        not parts
        or not all(x in text for x in parts)
        or sources["schematic"] not in page.read_text()
    ):
        raise ValueError("Schematic reference or part label missing")
    return {
        "poppy": groups,
        "servo_positions": sum(counts.values()),
        "documented_mx_controllers": mx,
        "checked_board_labels": sorted(parts),
    }


def run(root):
    edges, sources = records()
    graph = inventory(root)
    traversed = list(walk(edges + graph, "material:copper", 2, True))
    return {
        "designs": designs(root / "industry", edges, sources),
        "reviewed_edges": len(edges),
        "inventory": Counter(e.kind for e in graph),
        "processes_with_direct_refinery_copper": len(
            {e.start for _, e in traversed if e.kind == "records_input"}
        ),
        "inventory_nodes": len({v for e in graph for v in (e.start, e.end)}),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("node", help="Exact node or substring with --find")
    ap.add_argument("--root", type=Path, help="Add uslci-v1 from ROOT/source-cache")
    ap.add_argument("--find", action="store_true")
    ap.add_argument("--reverse", action="store_true")
    ap.add_argument("--hops", default=3, type=int, choices=range(1, 9))
    ap.add_argument("--limit", default=30, type=int)
    ap.add_argument(
        "--on", type=date.fromisoformat, help="Only dated ownership links covering YYYY-MM-DD"
    )
    ap.add_argument(
        "--kit", action="store_true", help="Include the Berkeley kit and mineral stages"
    )
    ap.add_argument("--centers", action="store_true", help="Include data center designs and cases")
    args = ap.parse_args()
    if (args.root or args.kit or args.centers) and args.on:
        ap.error("Use --on by itself for dated ownership links.")
    if args.limit < 1:
        ap.error("A positive output limit is required")
    edges, sources = records(args.on, kit=args.kit, centers=args.centers)
    if args.root:
        edges.extend(inventory(args.root))
        sources["inventory"] = "../../data/collections/uslci-v1.json"
    if args.find:
        rows = sorted(
            {s for e in edges for s in (e.start, e.end) if args.node.casefold() in s.casefold()}
        )
    else:
        rows = [
            {"depth": d, **e._asdict(), "source": sources[e.source]}
            for d, e in walk(edges, args.node, args.hops, args.reverse)
        ]
    if not rows:
        ap.error("No matching nodes or edges in this direction")
    print(json.dumps({"total": len(rows), "shown": rows[: args.limit]}, indent=2))


if __name__ == "__main__":
    main()
