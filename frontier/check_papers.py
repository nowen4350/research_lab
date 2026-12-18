"""Verify reviewed graph identifiers and directed citations against the installed library."""

import json
import subprocess
import sys
from itertools import batched
from pathlib import Path

import graph

ROOT = Path(__file__).resolve().parents[1]


def lookup(operation, refs):
    """Use the same read-only local command as an interactive paper search."""
    return json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "papers", "--json", operation, *refs], cwd=ROOT
        )
    )


def check(paths, query=lookup):
    papers = set()
    citations = set()
    for path in paths:
        doc = graph.parse(path.read_bytes())
        graph.validate(doc)
        for link in doc["links"]:
            source, target = link["source"], link["target"]
            papers.add(source)
            if link["relation"] != graph.USE:
                papers.add(target)
            if link["relation"] == "cites":
                citations.add((source, target, link["snapshot"]))
    if not citations:
        raise ValueError("No PubMed citations to check")

    flagged = []
    for prefix in ("pmid:", "arxiv:"):
        for refs in batched(sorted(p for p in papers if p.startswith(prefix)), 500):
            found = query("cards", refs)
            present = {p["ref"] for p in found if not p.get("missing")}
            if present != set(refs) or len(found) != len(refs):
                raise ValueError(f"Unresolved paper identifiers: {sorted(set(refs) - present)}")
            flagged.extend(p["ref"] for p in found if p["flagged"])

    # Ten edges have at most twenty endpoints, the library's overlap limit.
    for batch in batched(sorted(citations), 10):
        ids = sorted({ref for source, target, _ in batch for ref in (source, target)})
        records = query("overlap", ids)
        if any(snapshot != records["snapshot"] for _, _, snapshot in batch):
            raise ValueError("A citation was recorded on another PubMed snapshot")
        by_source = {p["ref"]: p["cites_selected"] for p in records["papers"]}
        for source, target, _ in batch:
            if target not in by_source.get(source, ()):
                raise ValueError(f"Missing recorded citation from {source} to {target}")
    return len(papers), len(citations), sorted(flagged)


if __name__ == "__main__":
    n, edges, flags = check(sorted((ROOT / "frontier/graphs").glob("*.json")))
    print(f"Resolved {n} papers and confirmed {edges} distinct directed PubMed citations.")
    if flags:
        print("Check publication status for", *flags)
