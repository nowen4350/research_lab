"""Small, question-scoped paper graphs. Import only IDs and explicit evidence fields."""

import json
import re

import ledger as book

SCHEMA = json.loads((book.HERE / "paper-links.schema.json").read_text())
DEFS = SCHEMA["$defs"]
READINGS = DEFS["reading"]["properties"]["relation"]["enum"]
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
    return dict(version=1, question=question, links=edges)


def validate(doc):
    if (
        set(doc) != set(SCHEMA["required"])
        or type(doc["version"]) is not int
        or doc["version"] != SCHEMA["properties"]["version"]["const"]
        or not isinstance(doc["question"], str)
        or not re.fullmatch(SCHEMA["properties"]["question"]["pattern"], doc["question"])
        or not isinstance(doc["links"], list)
        or not doc["links"]
    ):
        raise ValueError("Expected a version 1 graph with a question ID and nonempty links")
    seen = set()
    first = set()
    for edge in doc["links"]:
        if not isinstance(edge, dict) or edge.get("relation") not in ["cites", *READINGS]:
            raise ValueError("Unknown paper relation")
        cite = edge["relation"] == "cites"
        expected = DEFS["citation" if cite else "reading"]["required"]
        if set(edge) != set(expected) or not all(
            isinstance(v, str) and v.isprintable() and re.fullmatch(DEFS["line"]["pattern"], v)
            for v in edge.values()
        ):
            raise ValueError(f"Expected one nonblank line for each of {', '.join(expected)}")
        source = paper(edge["source"], pmid=cite)
        target = paper(edge["target"], pmid=cite)
        key = source, edge["relation"], target
        if source == target or key in seen:
            raise ValueError("Self-link or duplicate paper link")
        seen.add(key)
        if edge["relation"] == "first_read":
            if source in first:
                raise ValueError(f"Two first reads for {source}")
            first.add(source)


def load(db, doc):
    """Add one complete document atomically. A retry never changes existing evidence."""
    validate(doc)
    key = doc["question"]
    added = 0
    with book.writing(db):
        book.item(db, key)
        for edge in doc["links"]:
            values = (key, *(edge.get(field) for field in FIELDS))
            result = db.execute(
                """
                INSERT INTO paper_links
                    (question_id,source,relation,target,snapshot,author,locator,reason)
                VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(question_id,source,relation,target)
                DO NOTHING""",
                values,
            )
            if result.rowcount:
                added += 1
            else:
                existing = db.execute(
                    """
                    SELECT snapshot,author,locator,reason FROM paper_links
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
            params.append(paper(ref))
    if relation is not None:
        conditions.append("relation=?")
        params.append(relation)
    rows = db.execute(
        f"SELECT {','.join(FIELDS)} FROM paper_links WHERE {' AND '.join(conditions)} "
        "ORDER BY source,relation,target",
        params,
    )
    return {
        "version": 1,
        "question": key,
        "links": [{k: v for k, v in dict(row).items() if v is not None} for row in rows],
    }
