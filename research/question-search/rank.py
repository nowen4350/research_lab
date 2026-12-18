"""Rank clinical search results from a private PubMed warehouse, without judgments."""

import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import duckdb
from materials import NEEDS, load, pins

FAMILIES = {
    "diagnosis": [
        "diagnos",
        "differential",
        "present",
        "manifest",
        "mimic",
        "syndrome",
        "etiolog",
        "recogn",
    ],
    "test": ["imag", "screen", "detect", "sensitiv", "specific", "biops", "assay", "marker"],
    "treatment": [
        "treat",
        "therap",
        "management",
        "intervent",
        "random",
        "efficac",
        "outcome",
        "surg",
    ],
}
ROTATE = dict(zip(NEEDS, NEEDS[1:] + NEEDS[:1], strict=True))
STOP = set(
    [
        "and",
        "are",
        "after",
        "also",
        "been",
        "but",
        "for",
        "from",
        "had",
        "has",
        "have",
        "her",
        "him",
        "his",
        "into",
        "its",
        "man",
        "men",
        "old",
        "patient",
        "patients",
        "presents",
        "presented",
        "presenting",
        "she",
        "the",
        "their",
        "them",
        "they",
        "this",
        "was",
        "were",
        "who",
        "with",
        "woman",
        "women",
        "year",
        "years",
        "history",
        "current",
        "previous",
        "ago",
        "days",
        "weeks",
        "months",
    ]
)
WORD = re.compile("[a-z0-9]+")
EXCLUDE = [
    "Retracted Publication",
    "Retraction of Publication",
    "Published Erratum",
    "Expression of Concern",
]


def message(*values):
    print(*values, file=sys.stderr, flush=True)


def expression(text):
    terms = sorted(
        {w for w in WORD.findall(text.lower()) if len(w) >= 3 and not w.isdigit() and w not in STOP}
    )
    if not terms:
        raise ValueError("Empty search after tokenization")
    return " OR ".join(f'"{w}"' for w in terms)


def populate(db, index, ids):
    """Enforce a unique mapping before testing flags or reading article text."""
    db.execute(
        """
        CREATE TEMP TABLE mapped AS
        SELECT pmc, min(pmid) AS pmid, count(*) AS n FROM articles
        SEMI JOIN (SELECT 'PMC' || unnest(?) AS pmc) wanted USING (pmc)
        GROUP BY pmc""",
        [ids],
    )
    matched, ambiguous = db.execute(
        "SELECT count(*),count(*) FILTER (WHERE n>1) FROM mapped"
    ).fetchone()
    stats = dict(
        eligible=len(ids),
        unmatched=len(ids) - matched,
        ambiguous=ambiguous,
        flagged=0,
        blank=0,
        indexed=0,
        title_only=0,
        abstract_only=0,
    )
    message("Matched", matched, "IDs including", ambiguous, "ambiguous")
    index.execute(
        "CREATE VIRTUAL TABLE docs USING fts5(title, abstract, tokenize='porter unicode61')"
    )
    rows = db.execute(
        """
        SELECT m.pmc, a.title, a.abstract, list_has_any(a.publication_types, ?)
        FROM articles a JOIN mapped m ON a.pmid=m.pmid WHERE m.n=1""",
        [EXCLUDE],
    )
    with index:
        while batch := rows.fetchmany(2048):
            usable = []
            for pmc, title, abstract, flagged in batch:
                title, abstract = (title or "").strip(), (abstract or "").strip()
                if flagged:
                    stats["flagged"] += 1
                elif not title and not abstract:
                    stats["blank"] += 1
                else:
                    usable.append((int(pmc[3:]), title, abstract))
                    stats["title_only"] += not abstract
                    stats["abstract_only"] += not title
            index.executemany("INSERT INTO docs(rowid,title,abstract) VALUES (?,?,?)", usable)
            stats["indexed"] += len(usable)
            if stats["indexed"] // 100000 != (stats["indexed"] - len(usable)) // 100000:
                message("Indexed", stats["indexed"])
    total = sum(stats[k] for k in ("unmatched", "ambiguous", "flagged", "blank", "indexed"))
    if not stats["indexed"] or total != len(ids):
        raise ValueError("The index counts must account for the entire candidate list")
    return stats


def candidates(index, text):
    rows = index.execute(
        """
        SELECT rowid,title,abstract,bm25(docs,2.0,1.0) AS distance
        FROM docs WHERE docs MATCH ? ORDER BY distance,rowid LIMIT 100""",
        [expression(text)],
    )
    hits = {}
    for pmc, title, abstract, distance in rows:
        words = set(WORD.findall((title + " " + abstract).lower()))
        counts = {
            kind: sum(any(w.startswith(prefix) for w in words) for prefix in terms)
            for kind, terms in FAMILIES.items()
        }
        hits[pmc] = (-distance, counts)
    if len(hits) < 5:
        raise ValueError("Fewer than five candidates for a case")
    return hits


def citations(db, ids):
    rows = db.execute(
        """
        SELECT pmc,pmid,reference_pmids FROM articles
        SEMI JOIN (SELECT 'PMC' || unnest(?) AS pmc) wanted USING (pmc)
        """,
        [sorted(ids)],
    ).fetchall()
    mapping = {pmid: int(pmc[3:]) for pmc, pmid, _ in rows}
    if len(rows) != len(ids) or set(mapping.values()) != ids:
        raise ValueError("Candidate IDs changed between lookup and reference join")
    return {
        mapping[i]: {mapping[j] for j in refs or [] if j in mapping and j != i}
        for _, i, refs in rows
    }


def rankings(hits, kind, refs):
    def order(count):
        def key(p):
            return (-hits[p][0] * (1 + 0.05 * min(3, count(p))), p)

        return sorted(hits, key=key)

    votes = Counter(t for p in hits for t in refs[p] if t in hits)
    return {
        "summary": order(lambda _: 0),
        "question": order(lambda p: hits[p][1][kind]),
        "wrong": order(lambda p: hits[p][1][ROTATE[kind]]),
        "citations": order(lambda p: votes[p]),
    }


def predict(db, ids, cases, *, transfer=False):
    snapshot = db.execute("SELECT id FROM snapshot").fetchone()[0]
    db.execute("SET enable_progress_bar=false")
    pools = {}
    augmented = {}
    with closing(sqlite3.connect(":memory:")) as index:
        index.execute("PRAGMA temp_store=MEMORY")
        coverage = populate(db, index, ids)
        # Keep the exclusions in the private file to distinguish unavailable
        # papers from failures of retrieval when we eventually open the grades.
        absent = set(map(int, ids))
        absent.difference_update(p for (p,) in index.execute("SELECT rowid FROM docs"))
        for key, (_kind, summary, extra) in sorted(cases.items()):
            pools[key] = candidates(index, summary)
            if extra:
                augmented[key] = list(candidates(index, summary + " " + extra))
            if len(pools) % 10 == 0:
                message("Ranked", len(pools), "case summaries")
    refs = citations(db, {p for hits in pools.values() for p in hits})
    results = []
    for (year, i), hits in pools.items():
        kind = cases[year, i][0]
        orders = rankings(hits, kind, refs)
        if (year, i) in augmented:
            orders["context"] = augmented[year, i]
        results.append(dict(year=year, topic=i, kind=kind, orders=orders))
    return dict(
        snapshot=snapshot,
        coverage=coverage,
        unavailable=sorted(absent),
        sqlite=sqlite3.sqlite_version,
        duckdb=duckdb.__version__,
        inputs=pins(transfer),
        results=results,
    )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="native PubMed DuckDB file")
    parser.add_argument("inputs", type=Path, help="pinned eligibility and topic files")
    parser.add_argument("--transfer", action="store_true", help="rank the 30 new summaries")
    args = parser.parse_args()
    ids, cases = load(args.inputs, transfer=args.transfer)
    config = {
        "threads": 2,
        "memory_limit": "4GiB",
        "temp_directory": "",
    }
    with duckdb.connect(str(args.database), read_only=True, config=config) as db:
        db.execute("SET enable_external_access=false")
        result = predict(db, ids, cases, transfer=args.transfer)
    message("Coverage", result["coverage"])
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
