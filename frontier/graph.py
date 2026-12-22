"""Small, question-scoped paper graphs. Import only IDs and explicit evidence fields."""

import json
import re
from math import comb

import question_ledger as book

SCHEMA = json.loads((book.HERE / "paper-links.schema.json").read_text())
DEFS = SCHEMA["$defs"]
READINGS = DEFS["reading"]["properties"]["relation"]["enum"]
USE = DEFS["use"]["properties"]["relation"]["const"]
FIELDS = ("source", "relation", "target", "snapshot", "author", "locator", "reason")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated JSON key")
    return obj


def parse(text):
    obj = json.loads(text, object_pairs_hook=unique_object)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    return obj


def paper(ref, *, pmid=False):
    patterns = [DEFS["pmid"]["pattern"]]
    if not pmid:
        patterns.append(DEFS["paper"]["anyOf"][1]["pattern"])
    if not isinstance(ref, str) or not any(re.fullmatch(p, ref) for p in patterns):
        raise ValueError("Expected a PMID" if pmid else "Expected a PMID or arXiv ID")
    return ref


def dataset(ref):
    if not isinstance(ref, str) or not re.fullmatch(DEFS["dataset"]["pattern"], ref):
        raise ValueError("Expected a dataset release such as data:gbd:2021")
    return ref


def document(key, links):
    return {"version": version(links), "question": key, "links": links}


def version(links):
    return 2 if any(link["relation"] == USE for link in links) else 1


def citations(question, data):
    """Use only explicit directed references from papers show or overlap."""
    edges = []
    if "papers" in data:
        rows = data["papers"]
        if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
            raise ValueError("Expected papers overlap output")
        refs = {paper(r.get("ref"), pmid=True) for r in rows}
        if len(refs) != len(rows):
            raise ValueError("Repeated paper in overlap")
        field = "cites_selected"
    else:
        rows, refs, field = [data], None, "references"
    for row in rows:
        source = paper(row.get("ref"), pmid=True)
        if not isinstance(row.get(field), list):
            raise ValueError("Expected JSON from papers show or overlap")
        for ref in row[field]:
            target = paper(ref, pmid=True)
            if refs is not None and target not in refs:
                raise ValueError("Citation outside the selected papers")
            if target != source:
                edges.append(
                    dict(
                        source=source,
                        relation="cites",
                        target=target,
                        snapshot=data.get("snapshot"),
                    )
                )
    if not edges:
        raise ValueError("No recorded citations in this selection. No links added.")
    return document(question, edges)


def validate(doc):
    if (
        set(doc) != set(SCHEMA["required"])
        or type(doc["version"]) is not int
        or doc["version"] not in SCHEMA["properties"]["version"]["enum"]
        or not isinstance(doc["question"], str)
        or not re.fullmatch(SCHEMA["properties"]["question"]["pattern"], doc["question"])
        or not isinstance(doc["links"], list)
        or not doc["links"]
    ):
        raise ValueError("Expected a versioned graph with a question ID and nonempty links")
    seen = set()
    first = set()
    for edge in doc["links"]:
        if not isinstance(edge, dict) or edge.get("relation") not in ["cites", USE, *READINGS]:
            raise ValueError("Unknown paper relation")
        cite = edge["relation"] == "cites"
        use = edge["relation"] == USE
        expected = DEFS["citation" if cite else "use" if use else "reading"]["required"]
        if set(edge) != set(expected) or not all(
            isinstance(v, str) and v.isprintable() and re.fullmatch(DEFS["line"]["pattern"], v)
            for v in edge.values()
        ):
            raise ValueError(f"Expected one nonblank line for each of {', '.join(expected)}")
        source = paper(edge["source"], pmid=cite)
        target = dataset(edge["target"]) if use else paper(edge["target"], pmid=cite)
        key = source, edge["relation"], target
        if source == target or key in seen:
            raise ValueError("Self-link or duplicate paper link")
        seen.add(key)
        if edge["relation"] == "first_read":
            if source in first:
                raise ValueError(f"Two first reads for {source}")
            first.add(source)
    if doc["version"] != version(doc["links"]):
        raise ValueError("Use version 2 exactly when a dataset link is present")


def link_view(db):
    if db.execute("PRAGMA table_info(research_links)").fetchone():
        return "research_links"
    return "paper_links"


def load_catalog(db, root=book.HERE):
    """A conflicting graph must leave the prior questions, answers and paper links together."""
    entries, results = book.catalog(root)
    with book.writing(db):
        added = book.seed(db, entries, results)
        links = sum(
            load(db, parse(path.read_bytes()))["added"]
            for path in sorted((root / "graphs").glob("*.json"))
        )
    return added, links


def load(db, doc):
    """Add one complete document atomically. A retry never changes existing evidence."""
    validate(doc)
    key = doc["question"]
    added = 0
    with book.writing(db):
        book.item(db, key)
        view = link_view(db)
        if doc["version"] == 2 and view == "paper_links":
            raise ValueError("Run init --empty to add dataset links to this notebook")
        for edge in doc["links"]:
            values = (key, *(edge.get(field) for field in FIELDS))
            if edge["relation"] == USE:
                result = db.execute(
                    """INSERT INTO dataset_links
                       (question_id,source,target,author,locator,reason)
                       VALUES (?,?,?,?,?,?) ON CONFLICT(question_id,source,target) DO NOTHING""",
                    (
                        key,
                        edge["source"],
                        edge["target"],
                        edge["author"],
                        edge["locator"],
                        edge["reason"],
                    ),
                )
            else:
                result = db.execute(
                    """INSERT INTO paper_links
                       (question_id,source,relation,target,snapshot,author,locator,reason)
                       VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(question_id,source,relation,target)
                       DO NOTHING""",
                    values,
                )
            if result.rowcount:
                added += 1
            else:
                existing = db.execute(
                    f"""
                    SELECT snapshot,author,locator,reason FROM {view}
                    WHERE question_id=? AND source=? AND relation=? AND target=?""",
                    values[:4],
                ).fetchone()
                if tuple(existing) != values[4:]:
                    raise ValueError(f"Conflicting paper link for {key} {values[1:4]}")
    return {"question": key, "added": added, "unchanged": len(doc["links"]) - added}


def select(db, key, source=None, target=None, relation=None):
    book.item(db, key)
    conditions, params = ["question_id=?"], [key]
    for col, ref in (("source", source), ("target", target)):
        if ref is not None:
            conditions.append(col + "=?")
            params.append(
                dataset(ref) if col == "target" and ref.startswith("data:") else paper(ref)
            )
    if relation is not None:
        conditions.append("relation=?")
        params.append(relation)
    rows = db.execute(
        f"SELECT {','.join(FIELDS)} FROM {link_view(db)} WHERE {' AND '.join(conditions)} "
        "ORDER BY source,relation,target",
        params,
    )
    return document(key, [{k: v for k, v in dict(row).items() if v is not None} for row in rows])


def reuse(db, key, release, reference):
    """Compare documented dataset use with two citation clues in this question only."""
    uses = select(db, key, target=dataset(release), relation=USE)["links"]
    papers = {edge["source"] for edge in uses}
    if len(papers) < 2:
        raise ValueError("Need at least two reports with documented use of this release")
    if any(not ref.startswith("pmid:") for ref in papers):
        raise ValueError("Citation comparison needs PubMed IDs for every included report")
    if paper(reference, pmid=True) in papers:
        raise ValueError("Choose a reference outside the reports being compared")
    citations = select(db, key, relation="cites")["links"]
    direct, citing = set(), set()
    snapshots = set()
    for edge in citations:
        source, target = edge["source"], edge["target"]
        if source in papers:
            snapshots.add(edge["snapshot"])
        if source in papers and target == reference:
            citing.add(source)
        if source in papers and target in papers:
            direct.add(frozenset((source, target)))
    shared = comb(len(citing), 2)
    both = sum(pair <= citing for pair in direct)
    pairs = comb(len(papers), 2)
    either = len(direct) + shared - both
    return {
        "question": key,
        "dataset": release,
        "reference": reference,
        "citation_snapshots": sorted(snapshots),
        "reports": len(papers),
        "cite_reference": len(citing),
        "pairs": pairs,
        "direct_pairs": len(direct),
        "pairs_citing_reference": shared,
        "both": both,
        "either": either,
        "neither": pairs - either,
    }
