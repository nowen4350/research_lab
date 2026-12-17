"""Private PubMed cache, citation neighborhoods, and registry references."""

import gzip
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOPICS = ("breast", "biliary", "gastric", "voi")
NCT = re.compile(r"\bNCT\s?(\d{8})\b", re.I)


@dataclass(slots=True)
class Paper:
    pmid: int
    year: int
    topics: tuple[str, ...]
    title: str
    abstract: str
    doi: str | None
    types: tuple[str, ...]
    refs: frozenset[int]

    @property
    def text(self):
        return f"{self.title} {self.abstract}"

    @property
    def registrations(self):
        return {"NCT" + num for num in NCT.findall(self.text)}

    @property
    def rct(self):
        return "Randomized Controlled Trial" in self.types


def read_cache(path):
    records = {}
    with gzip.open(path, "rt") as f:
        header = json.loads(next(f))
        for row in f:
            pmid, year, *flags, title, abstract, doi, types, refs = json.loads(row)
            if pmid in records:
                raise ValueError(f"Duplicate PMID {pmid}")
            topics = tuple(t for t, on in zip(TOPICS, flags, strict=True) if on)
            records[pmid] = Paper(
                pmid,
                year,
                topics,
                title or "",
                abstract or "",
                doi,
                tuple(types or ()),
                frozenset(refs or ()) - {pmid},
            )
    if not records:
        raise ValueError("Empty screen")
    return header, records


def registry_links(study):
    entries = study["protocolSection"].get("referencesModule", {}).get("references", [])
    for ref in entries:
        if ref.get("pmid") and ref.get("type") in {"RESULT", "DERIVED"}:
            yield int(ref["pmid"]), ref["type"]


def neighbors(records, registry, threshold=2):
    """Count distinct citing PMIDs per title screen. Exclude background registry citations."""
    counts = {topic: Counter() for topic in TOPICS}
    for paper in records.values():
        for topic in paper.topics:
            counts[topic].update(paper.refs)
    references = {topic: {i for i, n in c.items() if n >= threshold} for topic, c in counts.items()}
    trials = {
        topic: {i for row in registry.get(topic, {}).values() for i, _ in registry_links(row)}
        for topic in TOPICS
    }
    return references, trials


def inputs(folder):
    header, records = read_cache(folder / "cohort.jsonl.gz")
    registry = json.loads((folder / "registry/snapshot.json").read_bytes())
    return header, records, registry


def combined(folder):
    header, records, registry = inputs(folder)
    extra_header, extra = read_cache(folder / "neighbors.jsonl.gz")
    if extra_header["snapshot"] != header["snapshot"] or records.keys() & extra.keys():
        raise ValueError("Snapshots differ or the two PMID groups overlap")
    return header, records | extra, registry


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    header, records, registry = inputs(args.folder)
    refs, results = neighbors(records, registry["studies"])
    ids = set().union(*refs.values(), *results.values()) - records.keys()
    if not ids:
        raise ValueError("No citation neighbors")
    (args.folder / "requested.json").write_text(json.dumps(sorted(ids)))
    print(len(ids), "additional identifiers requested")
