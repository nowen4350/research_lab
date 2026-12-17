"""Read a complete snapshot and return the best matching records across all its parts."""

import json
from collections import Counter
from contextlib import closing
from pathlib import Path

from .index import FLAG, LAYOUT, connect, reading_id, warehouse
from .query import SOURCES, Query, identify

FIELDS = "ref, year, docs.title, venue, has_abstract, flagged, has_text, cites"


def card(source, row):
    ref, year, title, venue, abstract, flag, body, cites = row
    return {
        "source": source,
        "ref": ("pmid:" if source == "pubmed" else "arxiv:") + str(ref),
        "year": year,
        "title": title or "",
        "venue": venue or "",
        "has_abstract": bool(abstract),
        "flagged": bool(flag),
        "has_text": bool(body),
        "cites": cites,
    }


def read_manifest(folder, source):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if source not in SOURCES or manifest["source"] != source or manifest["layout"] != LAYOUT:
        raise ValueError("This search index does not match the requested collection")
    n = 0
    for part in manifest["parts"]:
        data = part["selection"]
        if (
            part["file"] != f"{n:010d}.sqlite3"
            or data["source"] != source
            or data["snapshot"] != manifest["snapshot"]
            or data["start"] != n
            or data["length"] != part["counts"]["records"]
            or part["bytes"] != (folder / part["file"]).stat().st_size
        ):
            raise ValueError("Missing or inconsistent index part")
        n += data["length"]
    if not n or n != manifest["size"] or n != manifest["counts"]["records"]:
        raise ValueError("Incomplete search index")
    return manifest


class Catalog:
    def __init__(self, source, index, database):
        self.source = source
        self.folder = Path(index)
        self.path = Path(database)
        self.manifest = read_manifest(self.folder, source)
        self.info = {k: self.manifest[k] for k in ("snapshot", "credit", "counts")}
        if source == "arxiv":
            if reading_id(self.path) != self.info["snapshot"]:
                raise ValueError("Index and arXiv reading file have different snapshots")
        else:
            with warehouse(self.path, source) as db:
                if db.execute("SELECT id FROM snapshot").fetchone()[0] != self.info["snapshot"]:
                    raise ValueError("Index and PubMed warehouse have different snapshots")

    def parts(self):
        for part in self.manifest["parts"]:
            with closing(connect(self.folder / part["file"])) as db:
                info = json.loads(db.execute("SELECT data FROM info").fetchone()[0])
                if info["selection"] != part["selection"]:
                    raise ValueError("Index belongs to a different snapshot")
                yield db

    def search(self, query: Query):
        if self.source not in query.collections or query.scope == "body":
            raise ValueError("Use the local Markdown reader for body queries")
        condition, values = query.filters()
        select = f" FROM words JOIN docs ON docs.id=words.rowid WHERE words MATCH ? AND {condition}"
        args = [query.match(), *values]
        years, hits = Counter(), []
        for db in self.parts():
            batch = db.execute(
                f"SELECT {FIELDS}{select} ORDER BY {query.ordering} LIMIT ?",
                [*args, query.size + 1],
            ).fetchall()
            if len(batch) <= query.size:
                years.update(str(row[1] or "unknown") for row in batch)
            else:
                for year, n in db.execute("SELECT year,count(*)" + select + " GROUP BY year", args):
                    years[str(year or "unknown")] += n
            hits.extend(card(self.source, row) for row in batch[: query.size])
            if len(hits) > 3 * query.size:
                hits = query.ranked(hits)[: query.size]
        return self.summary(years, query.ranked(hits)[: query.size])

    def summary(self, years, hits):
        return {
            "snapshot": self.info["snapshot"],
            "total": sum(years.values()),
            "years": dict(years),
            "hits": hits,
        }

    def cards(self, refs):
        # Resolve a batch of outgoing references across the index in one pass.
        if not refs or len(refs) > 500:
            raise ValueError("Choose between 1 and 500 references")
        ids = [identify(ref) for ref in refs]
        if any(source != self.source for source, _ in ids):
            raise ValueError("References must belong to the selected collection")
        params = [value for _, value in ids]
        marks = ",".join("?" for _ in params)
        found = {}
        for db in self.parts():
            for row in db.execute(f"SELECT {FIELDS} FROM docs WHERE ref IN ({marks})", params):
                found[row[0]] = card(self.source, row)
            if len(found) == len(set(params)):
                break
        return [
            found.get(value) or {"ref": ref, "missing": True}
            for ref, value in zip(refs, params, strict=True)
        ]

    def overlap(self, refs):
        """Keep a directed graph. A shared source is a lead, never proof of dependence."""
        if self.source != "pubmed" or not isinstance(refs, list) or not 2 <= len(refs) <= 20:
            raise ValueError("Choose 2–20 different PubMed records")
        ids = [identify(r) for r in refs]
        if any(s != "pubmed" for s, _ in ids) or len(set(ids)) != len(ids):
            raise ValueError("Choose 2–20 different PubMed records")
        values = [value for _, value in ids]
        marks = ",".join("?" for _ in values)
        with warehouse(self.path, "pubmed") as db:
            if db.execute("SELECT id FROM snapshot").fetchone()[0] != self.info["snapshot"]:
                raise ValueError("Index and PubMed warehouse have different snapshots")
            rows = db.execute(
                f"SELECT pmid, reference_pmids FROM articles WHERE pmid IN ({marks})", values
            ).fetchall()
        if len(rows) != len(values):
            raise ValueError("One or more PMIDs are absent from this snapshot")
        edges = {k: set(v or []) - {None, k} for k, v in rows}
        counts = Counter(p for references in edges.values() for p in references)
        common = sorted((p for p in counts if counts[p] >= 2), key=lambda p: (-counts[p], -p))
        targets = [f"pmid:{p}" for p in common[:100]]
        shared = self.cards(targets) if targets else []
        for entry, pmid in zip(shared, common[:100], strict=True):
            entry["cited_by"] = [f"pmid:{p}" for p in values if pmid in edges[p]]
        papers = self.cards(refs)
        for paper, p in zip(papers, values, strict=True):
            paper["recorded"] = len(edges[p])
            paper["cites_selected"] = [f"pmid:{k}" for k in values if k in edges[p]]
        return {
            "papers": papers,
            "distinct": len(counts),
            "shared_total": len(common),
            "shared": shared,
            "snapshot": self.info["snapshot"],
        }

    def show(self, ref):
        source, value = identify(ref)
        if source != self.source:
            raise ValueError("Wrong collection for record lookup")
        with warehouse(self.path, source) as db:
            if source == "pubmed":
                if db.execute("SELECT id FROM snapshot").fetchone()[0] != self.info["snapshot"]:
                    raise ValueError("Index and PubMed warehouse have different snapshots")
                row = db.execute(
                    f"""SELECT pmid, year, title, journal, abstract, {FLAG}, doi, pmc,
                        list_slice(authors,1,10), len(authors), publication_types,
                        list_transform(mesh, lambda x: x.descriptor), keywords, reference_pmids
                        FROM articles WHERE pmid=?""",
                    [value],
                ).fetchone()
                if not row:
                    raise LookupError("PMID absent from the local snapshot")
                record = card(source, (*row[:6], False, None))
                names = [
                    author["collective_name"]
                    or " ".join(filter(None, (author["fore_name"], author["last_name"])))
                    for author in row[8] or []
                ]
                record.update(
                    authors=", ".join(filter(None, names))
                    + (" et al." if (row[9] or 0) > 10 else ""),
                    pmc=row[7],
                    types=row[10] or [],
                    subjects=row[11] or [],
                    keywords=row[12] or [],
                    references=[f"pmid:{pmid}" for pmid in dict.fromkeys(row[13] or []) if pmid],
                )
            else:
                row = db.execute(
                    """
                    SELECT arxiv_id, year(submitted), title, primary_category, abstract, false,
                           doi, authors, categories, has_text, citation_count, word_count,
                           submitted::VARCHAR, updated::VARCHAR, journal_ref
                    FROM papers WHERE arxiv_id=?
                """,
                    [value],
                ).fetchone()
                if not row:
                    raise LookupError("arXiv ID absent from the local snapshot")
                record = card(source, (*row[:6], row[9], row[10]))
                record.update(
                    authors=row[7] or "",
                    types=["Preprint"],
                    subjects=row[8] or [],
                    word_count=row[11],
                    submitted=row[12],
                    updated=row[13],
                    journal=row[14],
                )
        record.update(
            abstract=row[4] or "",
            doi=row[6],
            snapshot=self.info["snapshot"],
            credit=self.info["credit"],
        )
        return record

    def run(self, task):
        op = task["op"]
        if op == "info":
            return self.info
        if op == "search":
            return self.search(Query(**task["query"]))
        if op == "show":
            return self.show(task["ref"])
        if op == "cards":
            return self.cards(task["refs"])
        if op == "overlap":
            return self.overlap(task["refs"])
        raise ValueError("Unknown catalog operation")
