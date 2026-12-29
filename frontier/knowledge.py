"""Follow the lab's public evidence and proof dependencies in either direction."""

import argparse
import json
import sys
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass
from graphlib import TopologicalSorter
from pathlib import Path

from graph import unique_object
from knowledge_index import render
from knowledge_sources import build

ROOT = Path(__file__).resolve().parents[1]

# All arrows point from consumer to source. A review follows dependencies,
# never treating bare links, citations or workflow prerequisites as premises.
REVIEW = {"reports", "uses", "assumes", "calibrated_by", "applies", "challenged_by", "context"}
CONTEXT = {
    "references",
    "cites",
    "related",
    "needs",
    "lead",
    "first_read",
    "context",
    "challenged_by",
    "challenges",
    "mentions",
    "lists",
    "progress",
    "imports",
    "supports",
    "answer_location",
    "same_bytes",
    "listed_in",
}
DEPENDENCIES = {
    "reports",
    "uses",
    "assumes",
    "calibrated_by",
    "applies",
    "lean_uses",
    "defined_in",
    "field_of",
    "contains",
    "page_of",
    "pins",
    "origin",
    "revision",
    "toolchain",
    "uses_data",
    "answer",
}
STATUS = {
    "claim": {"conditional", "exploratory", "observed"},
    "assumption": {"scenario", "empirical", "hypothesis"},
    "model": {"scenario", "calibrated"},
    "evidence": {"observed", "synthetic"},
}


@dataclass(frozen=True, order=True)
class Link:
    source: str
    relation: str
    target: str
    locator: str
    reason: str = ""
    review: str = ""

    @property
    def dependency(self):
        return self.relation in DEPENDENCIES


class Knowledge:
    def __init__(self):
        self.nodes = {}
        self.edges = set()
        self.anchors = {}
        self.locations = {}
        self.base = None
        self.outgoing = defaultdict(list)
        self.incoming = defaultdict(list)

    def node(self, key, kind, **metadata):
        item = dict(kind=kind, **metadata)
        if self.nodes.setdefault(key, item) != item:
            raise ValueError(f"Conflicting records for {key}")
        return key

    def link(self, *args, **kwargs):
        edge = Link(*args, **kwargs)
        if edge in self.edges:
            if edge.review:
                raise ValueError(f"Duplicate review {edge}")
            return
        self.edges.add(edge)
        self.outgoing[edge.source].append(edge)
        self.incoming[edge.target].append(edge)

    def add_reviews(self, path, data):
        if set(data) != {"nodes", "links"} or not data["links"]:
            raise ValueError(f"Expected nodes and nonempty links in {path}")
        for item in data["nodes"]:
            key = item["id"]
            kind, _, name = key.partition(":")
            if (
                set(item) != {"id", "title", "status", "test"}
                or not all(isinstance(v, str) and v.strip() for v in item.values())
                or kind not in STATUS
                or not name
                or item["status"] not in STATUS[kind] | {"contested", "withdrawn"}
                or key in self.nodes
            ):
                raise ValueError(f"Invalid or duplicate review node {key}")
            self.node(
                key,
                kind,
                title=item["title"],
                status=item["status"],
                test=item["test"],
                review=path,
            )
        for row in data["links"]:
            if (
                set(row) != {"source", "relation", "targets", "locator", "reason"}
                or row["relation"] not in REVIEW
                or not isinstance(row["targets"], list)
                or not row["targets"]
                or not all(
                    isinstance(v, str) and v.strip()
                    for v in [row["source"], row["locator"], row["reason"], *row["targets"]]
                )
            ):
                raise ValueError(f"Invalid review in {path}: {row}")
            doc, _, section = row["locator"].partition("#")
            if doc not in self.anchors or (section and section not in self.anchors[doc]):
                raise ValueError(f"Missing review location {row['locator']}")
            for target in row["targets"]:
                self.link(
                    row["source"], row["relation"], target, row["locator"], row["reason"], path
                )

    def validate(self):
        order = TopologicalSorter()
        for e in sorted(self.edges):
            if e.relation not in DEPENDENCIES | CONTEXT:
                raise ValueError(f"Unknown edge type {e.relation}")
            if e.source not in self.nodes or e.target not in self.nodes:
                raise ValueError(f"Dangling link {e.source} → {e.target} at {e.locator}")
            if e.review:
                if self.nodes[e.source]["kind"] in {"theorem", "definition", "lean-file", "vendor"}:
                    raise ValueError(f"Attach empirical dependencies to the application: {e}")
                if e.relation == "assumes" and self.nodes[e.target]["kind"] != "assumption":
                    raise ValueError(f"Expected an assumption: {e}")
                if e.relation == "applies" and self.nodes[e.target]["kind"] != "theorem":
                    raise ValueError(f"Expected a theorem: {e}")
                if e.relation == "calibrated_by" and (
                    self.nodes[e.source]["kind"] != "assumption"
                    or self.nodes[e.target]["kind"] not in {"model", "evidence"}
                ):
                    raise ValueError(f"Expected an assumption and its evidence or model: {e}")
            if e.dependency:
                order.add(e.source, e.target)
        order.prepare()
        for key, item in self.nodes.items():
            deps = [e for e in self.outgoing.get(key, ()) if e.dependency]
            if item.get("status") == "empirical" and not any(
                e.relation == "calibrated_by"
                and self.nodes[e.target].get("status") in {"observed", "calibrated"}
                for e in deps
            ):
                raise ValueError(f"Empirical assumption without calibration: {key}")
            if item.get("status") in {"calibrated", "observed"} and not any(
                self.nodes[k]["kind"] in {"input", "article", "source", "dataset", "registry"}
                for k in self.walk(key)
            ):
                raise ValueError(f"No recorded source for {key}")
            if item.get("review") and item["kind"] != "assumption" and not deps:
                raise ValueError(f"Missing evidence or premise: {key}")
            if (
                item.get("review")
                and item.get("status") != "withdrawn"
                and not any(e.dependency for e in self.incoming.get(key, ()))
            ):
                raise ValueError(f"Unused review entry: {key}")

    def walk(self, key, *, reverse=False, references=False, depth=None):
        """One shortest path per reachable node. Preserve every edge in exports."""
        if key not in self.nodes:
            raise ValueError(f"Unknown ID {key}. Use find with part of a title or path.")
        links = self.incoming if reverse else self.outgoing
        paths = {key: ()}
        queue = deque([key])
        while queue:
            here = queue.popleft()
            if depth is not None and len(paths[here]) >= depth:
                continue
            for edge in sorted(links.get(here, ())):
                there = edge.source if reverse else edge.target
                if there in paths or (not edge.dependency and not references):
                    continue
                paths[there] = (*paths[here], edge)
                queue.append(there)
        del paths[key]
        return paths

    def consumers(self, roots, *, comparing=False):
        """One shortest route to a cause, starting at all causes at once."""
        paths = dict.fromkeys(sorted(roots), ())
        queue = deque(paths)
        while queue:
            key = queue.popleft()
            for edge in sorted(self.incoming.get(key, ())):
                if comparing and edge.relation == "field_of":
                    # Compared each selected numeric field separately.
                    continue
                follow = edge.dependency or (comparing and edge.relation == "challenged_by")
                if follow and edge.source not in paths:
                    paths[edge.source] = (edge, *paths[key])
                    queue.append(edge.source)
        return paths

    def affected(self, roots):
        return set(self.consumers(roots))

    def shared(self, keys, *, references=False):
        """Common upstream records, retaining the separate route from each consumer."""
        if len(set(keys)) < 2:
            raise ValueError("Compare at least two distinct IDs")
        paths = {key: self.walk(key, references=references) for key in keys}
        common = set.intersection(*(set(route) for route in paths.values()))
        for key in sorted(common):
            yield key, {root: route[key] for root, route in paths.items()}

    def brief(self, ids, without=()):
        """Compare reported claims without promoting citations or deleting premises."""
        unknown = sorted((set(ids) | set(without)) - self.nodes.keys())
        if unknown:
            raise ValueError(f"Unknown IDs {unknown}")
        claims = set()
        for key in ids:
            if self.nodes[key]["kind"] == "claim":
                claims.add(key)
                continue
            found = {
                e.target
                for e in self.outgoing.get(key, ())
                if e.relation == "reports" and self.nodes[e.target]["kind"] == "claim"
            }
            if not found:
                raise ValueError(f"No claims directly reported by {key}")
            claims.update(found)
        if not claims:
            raise ValueError("Select at least one claim or report")
        rows = {}
        for key in sorted(claims):
            paths = {key: (), **self.walk(key)}
            item = self.nodes[key]
            rows[key] = {
                "title": item["title"],
                "status": item["status"],
                "test": item["test"],
                "reports": sorted(
                    {e.locator for e in self.incoming.get(key, ()) if e.relation == "reports"}
                ),
                "assumptions": sorted(k for k in paths if self.nodes[k]["kind"] == "assumption"),
                "review": sorted(
                    k
                    for k in paths
                    if self.nodes[k].get("status") in {"withdrawn", "contested"}
                    or any(e.relation == "challenged_by" for e in self.outgoing.get(k, ()))
                ),
                "recheck": {
                    k: [key, *(edge.target for edge in paths[k])]
                    for k in sorted(set(without) & paths.keys())
                },
            }
        common = set.intersection(*(set(row["assumptions"]) for row in rows.values()))
        for row in rows.values():
            row["assumptions"] = sorted(set(row["assumptions"]) - common)
        return {"without": sorted(set(without)), "common": sorted(common), "claims": rows}

    def changes(self, previous, *, explanations=None):
        """Impact across revisions, including lost links and deleted nodes."""
        if previous.get("version") != 1 or not previous.get("nodes") or not previous.get("edges"):
            raise ValueError("Expected a previous knowledge export")
        old = Knowledge()
        old.nodes = previous["nodes"]
        for row in previous["edges"]:
            old.link(**{k: row[k] for k in Link.__annotations__})
        reasons = {}
        for key in old.nodes.keys() | self.nodes.keys():
            left, right = old.nodes.get(key), self.nodes.get(key)
            if left == right:
                continue
            if not left or not right:
                reasons[key] = "record added" if right else "record removed"
            elif left.get("status") != right.get("status"):
                reasons[key] = f"status {left.get('status')} → {right.get('status')}"
            elif left["kind"] == right["kind"] == "field":
                reasons[key] = f"value {left['value']} → {right['value']}"
            elif left.get("sha256") != right.get("sha256"):
                reasons[key] = "file contents changed"
            else:
                reasons[key] = "record changed"
        for e in sorted(self.edges ^ old.edges):
            if e.dependency or e.relation == "challenged_by":
                action = "added" if e in self.edges else "removed"
                reasons.setdefault(e.source, f"{action} {e.relation} · {e.target} · {e.locator}")
        changed = set(reasons)
        old_locations = previous.get("locations", {})
        for edge in sorted(self.edges & old.edges):
            if not edge.review or edge.locator not in old_locations:
                continue
            if old_locations[edge.locator] == self.locations.get(edge.locator):
                continue
            relevant = edge.dependency or edge.relation == "challenged_by"
            if relevant and self.nodes[edge.source]["kind"] in STATUS:
                reasons.setdefault(edge.source, f"revised passage · {edge.locator}")
        before = old.consumers(reasons, comparing=True)
        after = self.consumers(reasons, comparing=True)
        for key in sorted(before.keys() | after.keys()):
            label = "changed" if key in changed else "recheck"
            if key not in self.nodes:
                label = "removed"
            elif key not in old.nodes:
                label = "new"
            if explanations is not None:
                route = min((p[key] for p in (after, before) if key in p), key=len)
                cause = route[-1].target if route else key
                trail = "".join(f"{e.relation} → {e.target} · " for e in route)
                explanations[key] = trail + reasons[cause]
            yield key, label, self.nodes.get(key, old.nodes.get(key))["kind"]

    def register_papers(self, papers):
        """Give editorial priority only to a specific version with a reviewed result."""
        if not isinstance(papers, dict):
            raise ValueError("Expected a full-paper register keyed by path")
        for key, entry in papers.items():
            node = self.nodes.get(key, {})
            if (
                node.get("kind") != "paper"
                or not isinstance(entry, dict)
                or set(entry) != {"version", "sha256", "claim", "release", "review"}
                or not all(isinstance(v, str) and v.strip() for v in entry.values())
                or entry["sha256"] != node.get("sha256")
                or entry["review"] not in self.anchors.get(key, set())
            ):
                raise ValueError(f"Invalid or stale full paper: {key}")
            reviewed = {(e.relation, e.target) for e in self.outgoing[key] if e.review}
            claim = self.nodes.get(entry["claim"], {})
            if (
                ("reports", entry["claim"]) not in reviewed
                or claim.get("kind") != "claim"
                or claim.get("status") in {"withdrawn", "contested"}
                or ("uses", entry["release"]) not in reviewed
                or self.nodes.get(entry["release"], {}).get("kind") != "release"
            ):
                raise ValueError(f"Check the headline claim and release for {key}")
            node["full_paper"] = entry

    def reading_weight(self, key):
        """Editorial attention only. Never use this to weight empirical evidence."""
        return 2 if "full_paper" in self.nodes[key] else 1

    def rank(self, *, priority=False):
        """Distinct dependents, not the number of paths to each paper."""
        rows = []
        for key, node in self.nodes.items():
            if node["kind"] not in {
                "theorem",
                "assumption",
                "evidence",
                "model",
                "paper",
                "source",
                "input",
                "article",
            }:
                continue
            reached = self.walk(key, reverse=True)
            papers = {p for p in reached if self.nodes[p]["kind"] == "paper"}
            if papers:
                score = sum(self.reading_weight(p) for p in papers) if priority else len(papers)
                rows.append((score, len({p.split("/")[1] for p in papers}), key))
        return sorted(rows, key=lambda row: (-row[0], -row[1], row[2]))

    def gaps(self):
        # A paper can cite a single PDF page while the archive pins the whole
        # file. Require someone to classify that connection before relying on it.
        archived = defaultdict(set)
        for edge in self.edges:
            if edge.relation == "origin" and self.nodes[edge.source]["kind"] == "input":
                archived[edge.target].add(edge.source)
        for key, node in sorted(self.nodes.items()):
            kind = node["kind"]
            if kind == "paper":
                edges = self.outgoing.get(key, ())
                if not any(e.review and e.dependency for e in edges):
                    yield f"No reviewed dependencies · {key}"
                inputs = set(self.walk(key))
                for e in edges:
                    if e.review and e.relation == "context":
                        inputs.add(e.target)
                        if self.nodes[e.target]["kind"] == "entry":
                            inputs.update(self.walk(e.target))
                for ref in sorted({e.target for e in edges if e.relation == "references"}):
                    base = next(
                        (e.target for e in self.outgoing.get(ref, ()) if e.relation == "page_of"),
                        ref,
                    )
                    if base in archived and inputs.isdisjoint(archived[base]):
                        yield f"Unclassified archived citation · {key} · {ref}"
            if (
                kind == "entry"
                and key.startswith(("research/", "releases/"))
                and not any(e.review for e in self.incoming.get(key, ()))
                and not any(self.nodes[x]["kind"] == "paper" for x in self.walk(key, reverse=True))
            ):
                yield f"Unassigned study input · {key}"
            if (
                kind in {"theorem", "definition", "example", "model", "claim", "evidence"}
                and node.get("status") != "withdrawn"
                and not any(self.nodes[x]["kind"] == "paper" for x in self.walk(key, reverse=True))
            ):
                yield f"No companion paper · {key}"
            if kind in {"program", "record"} and not any(
                e.review for e in self.incoming.get(key, ())
            ):
                yield f"Unreviewed {kind} · {key}"

    def check(self):
        self.validate()
        counts = Counter(d["kind"] for d in self.nodes.values())
        for kind in ["theorem", "paper", "program", "claim", "assumption", "question", "input"]:
            if not counts[kind]:
                raise ValueError(f"Nothing indexed for {kind}")
        gaps = list(self.gaps())
        if gaps:
            raise ValueError("\n".join(gaps))
        print(
            f"{len(self.nodes)} nodes · {len(self.edges)} links · "
            f"{sum(bool(e.review) for e in self.edges)} reviewed links"
        )
        print(" · ".join(f"{n} {k}" for k, n in sorted(counts.items())))
        print(f"{len(gaps)} missing connections · use just knowledge gaps")

    def export(self):
        used = {e.locator for e in self.edges if e.review}
        return {
            "version": 1,
            "base_commit": self.base,
            "locations": {k: v for k, v in self.locations.items() if k in used},
            "nodes": self.nodes,
            "edges": [dict(**asdict(e), dependency=e.dependency) for e in sorted(self.edges)],
        }


def describe(db, key):
    item = db.nodes[key]
    edition = item.get("full_paper")
    tag = f"full paper v{edition['version']}" if edition else None
    return " · ".join(str(x) for x in (key, tag, item.get("status"), item.get("title")) if x)


def baseline(name, root):
    """Read a saved graph or reconstruct one from a named release in trusted history."""
    if not name.startswith("@"):
        return json.loads(Path(name).read_bytes(), object_pairs_hook=unique_object)
    sys.path.insert(0, str(root / "research"))
    try:
        import release
    finally:
        sys.path.pop(0)
    path = release.path_for(root, name[1:])
    lock = release.validate(json.loads(path.read_bytes(), object_pairs_hook=unique_object))
    with release.snapshot(root, lock["commit"]) as snapshot:
        if not (snapshot / "proofs/declarations.json").exists():
            raise ValueError(f"{name} predates the knowledge graph")
        old = Knowledge()
        build(old, snapshot, lock["commit"])
        old.validate()
        return old.export()


def report(db, args):
    if args.action == "check":
        db.check()
        index = ROOT / "frontier/knowledge-index.md"
        if not index.exists() or index.read_text() != render(db):
            raise ValueError("Regenerate with just knowledge index > frontier/knowledge-index.md")
        return
    db.validate()
    if args.action == "index":
        print(render(db), end="")
        return
    if args.action == "export":
        print(json.dumps(db.export(), ensure_ascii=False, sort_keys=True))
        return
    if args.action == "brief":
        brief = db.brief(args.ids, args.without)
        if args.json:
            print(json.dumps(brief, ensure_ascii=False, indent=2))
            return
        print("Shared premises · " + (", ".join(brief["common"]) or "none recorded"))
        if brief["without"]:
            print("If withdrawn · " + ", ".join(brief["without"]))
        for key, row in brief["claims"].items():
            print(describe(db, key))
            if row["assumptions"]:
                print("    Additional premises · " + ", ".join(row["assumptions"]))
            if row["review"]:
                print("    Existing concerns · " + ", ".join(row["review"]))
            for route in row["recheck"].values():
                print("    Recheck · " + " → ".join(route))
            if brief["without"] and not row["recheck"]:
                print("    No recorded dependency on the proposed withdrawals")
            print("    Test · " + row["test"])
            print("    " + ", ".join(row["reports"]))
        return
    if args.action == "gaps":
        rows = list(db.gaps())
    elif args.action == "changes":
        rows = []
        causes = {} if args.explain else None
        previous = baseline(args.previous, ROOT)
        for key, label, kind in db.changes(previous, explanations=causes):
            if not args.kind or kind == args.kind:
                suffix = f"\n    {causes[key]}" if causes else ""
                rows.append(f"{label} · {key}{suffix}")
    elif args.action == "shared":
        rows = []
        for key, paths in db.shared(args.ids, references=args.references):
            if args.kind and db.nodes[key]["kind"] != args.kind:
                continue
            routes = []
            for start, path in paths.items():
                label = "dependency" if all(e.dependency for e in path) else "reference"
                routes.append(f"    {label} · " + " → ".join([start, *(e.target for e in path)]))
            rows.append("\n".join([describe(db, key), *routes]))
        if not rows:
            print("No shared records found. Missing links and overlapping samples remain possible.")
    elif args.action == "risks":
        rows = []
        for key, item in sorted(db.nodes.items()):
            challenges = [e for e in db.outgoing.get(key, ()) if e.relation == "challenged_by"]
            if challenges or item.get("status") in {"withdrawn", "contested"}:
                touched = sorted(
                    x
                    for x in db.affected([key]) - {key}
                    if db.nodes[x]["kind"] in {"claim", "paper", "question"}
                )
                details = [item["test"]] if "test" in item else []
                for edge in sorted(challenges):
                    details.append(f"{edge.target} · {edge.reason}")
                rows.append("\n    ".join([describe(db, key), *details, " · ".join(touched)]))
    elif args.action in ("rank", "priority"):
        priority = args.action == "priority"
        unit = "review points" if priority else "papers"
        rows = [
            f"{n} {unit} · {m} studies · {describe(db, key)}"
            for n, m, key in db.rank(priority=priority)
            if not args.kind or db.nodes[key]["kind"] == args.kind
        ]
    elif args.action == "find":
        rows = [
            describe(db, key)
            for key in sorted(db.nodes, key=lambda k: (-db.reading_weight(k), k))
            if args.id.casefold() in describe(db, key).casefold()
        ]
    else:
        reverse = args.action == "impact"
        paths = db.walk(args.id, reverse=reverse, references=args.references, depth=args.depth)
        print(describe(db, args.id))
        rows = []
        for key, path in paths.items():
            node = db.nodes[key]
            if args.kind and node["kind"] != args.kind:
                continue
            edge = path[-1]
            trail = [args.id, *(e.source if reverse else e.target for e in path)]
            if reverse:
                trail.reverse()
            label = "reference" if any(not e.dependency for e in path) else "dependency"
            detail = f"  {edge.reason}" if edge.reason else ""
            if node.get("test"):
                detail += f"\n    Check · {node['test']}"
            rows.append(
                f"{len(path)}  {describe(db, key)}\n"
                f"    {label} · {' → '.join(trail)}\n"
                f"    {edge.relation} · {edge.locator}{detail}"
            )
        if db.nodes[args.id].get("test"):
            print(f"Check · {db.nodes[args.id]['test']}")
        if not rows and not args.references:
            print("No matching dependencies recorded. Try --references for context.")
            return
    if args.action == "find" and not rows:
        raise ValueError("No matching entries")
    print("\n".join(rows[: args.limit]))
    print(
        f"{len(rows)} results" + (" · truncated, raise --limit" if len(rows) > args.limit else "")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in (
        "check",
        "index",
        "export",
        "why",
        "impact",
        "find",
        "gaps",
        "rank",
        "priority",
        "changes",
        "shared",
        "risks",
        "brief",
    ):
        cmd = commands.add_parser(action)
        if action not in ("check", "index", "export", "brief"):
            cmd.add_argument("--limit", type=int, default=30)
        if action in ("why", "impact", "find"):
            cmd.add_argument("id")
        if action == "brief":
            cmd.add_argument("ids", nargs="+", help="papers reporting claims or claim IDs")
            cmd.add_argument("--without", action="append", default=[], help="premise to withdraw")
            cmd.add_argument("--json", action="store_true")
        if action == "changes":
            cmd.add_argument("previous", help="previous graph export or @release-name")
            cmd.add_argument("--explain", action="store_true", help="show one reason per alert")
        if action == "shared":
            cmd.add_argument("ids", nargs="+", help="look for inputs common to every ID")
        if action in ("why", "impact", "rank", "priority", "changes", "shared"):
            cmd.add_argument(
                "--kind", help="filter the output, retaining traversal through other kinds"
            )
        if action in ("why", "impact", "shared"):
            cmd.add_argument("--references", action="store_true", help="also follow context links")
        if action in ("why", "impact"):
            cmd.add_argument("--depth", type=int)
    args = parser.parse_args()
    if getattr(args, "limit", 1) < 1 or (
        getattr(args, "depth", None) is not None and args.depth < 1
    ):
        parser.error("Expected positive limits")
    db = Knowledge()
    try:
        build(db, ROOT)
        report(db, args)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
