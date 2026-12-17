"""Build a private, contentless FTS5 index. The warehouse remains read-only."""

import argparse
import hashlib
import json
import os
import sqlite3
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing, contextmanager
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

LAYOUT = 1
FLAG = """coalesce(list_has_any(publication_types, ['Retracted Publication',
    'Retraction of Publication', 'Expression of Concern', 'Published Erratum']), false)"""
CONFIG = {"threads": 1, "memory_limit": "2GiB", "temp_directory": ""}
# DuckDB connections to one file share the process-wide allowed_paths setting.
# Set it before locking external access and close that reader before the next one.
READERS = {name: threading.Lock() for name in ("arxiv", "pubmed")}


@contextmanager
def warehouse(path, source):
    with READERS[source], duckdb.connect(str(path), read_only=True, config=CONFIG) as db:
        db.execute("SET enable_progress_bar=false")
        if source == "arxiv":
            root = path.resolve().parent
            # The reading index references local catalog parts and its locator by absolute path.
            allowed = [str(p.resolve()) for p in root.glob("catalog-*/*.parquet")]
            allowed.extend(str(p.resolve()) for p in root.glob("markdown-*/locator.parquet"))
            db.execute("SET allowed_paths=?", [allowed])
        db.execute("SET enable_external_access=false")
        yield db


def reading_id(path):
    with path.open("rb") as file:
        return "reading-" + hashlib.file_digest(file, "sha256").hexdigest()[:16]


def describe(source, path):
    with warehouse(path, source) as db:
        if source == "pubmed":
            snapshot, credit = db.execute("SELECT id, credit FROM snapshot").fetchone()
            count, lo, hi = db.execute(
                "SELECT count(*), min(rowid), max(rowid) FROM articles"
            ).fetchone()
            if lo != 0 or hi != count - 1:
                raise ValueError("Expected dense rows in an immutable PubMed snapshot")
        else:
            count = db.execute("SELECT count(*) FROM papers").fetchone()[0]
            credit = "arXiv metadata, Crossref preprint counts and the local Markdown collection"
            snapshot = reading_id(path)
    if not count:
        raise ValueError("Cannot index an empty warehouse")
    return {
        "layout": LAYOUT,
        "source": source,
        "snapshot": snapshot,
        "credit": credit,
        "size": count,
    }


def connect(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)


def new_index(db):
    # Store token positions without a second copy of the original abstracts.
    db.executescript("""
        PRAGMA page_size=16384;
        PRAGMA temp_store=memory;
        CREATE TABLE docs (
            id INTEGER PRIMARY KEY, ref NOT NULL, year INTEGER, title TEXT, venue TEXT,
            has_abstract INTEGER NOT NULL, flagged INTEGER NOT NULL,
            has_text INTEGER NOT NULL, cites INTEGER
        );
        CREATE VIRTUAL TABLE words USING fts5(
            title, abstract, content='', columnsize=0, tokenize='unicode61 remove_diacritics 2'
        );
        INSERT INTO words(words, rank) VALUES('automerge', 0);
        INSERT INTO words(words, rank) VALUES('crisismerge', 256);
        CREATE TABLE info (data TEXT NOT NULL);
    """)


def fill(db, rows, start):
    # Increasing FTS rowids avoid flushing the pending token list on each out-of-order PMID.
    db.executemany(
        "INSERT INTO docs VALUES(?,?,?,?,?,?,?,?,?)",
        (
            (i, ref, year, title, venue, bool(abstract), flagged, body, cited)
            for i, (ref, year, title, venue, abstract, flagged, body, cited) in enumerate(
                rows, start
            )
        ),
    )
    db.executemany(
        "INSERT INTO words(rowid,title,abstract) VALUES(?,?,?)",
        ((i, row[2], row[4]) for i, row in enumerate(rows, start)),
    )


def stats(db):
    fields = ("records", "titles", "abstracts", "flagged", "bodies", "with_counts")
    sums = db.execute("""
        SELECT count(*), count(nullif(title,'')), sum(has_abstract), sum(flagged),
               sum(has_text), count(cites) FROM docs
    """).fetchone()
    return dict(zip(fields, sums, strict=True))


def build_part(cursor, folder, start, size, dataset):
    target = folder / f"{start:010d}.sqlite3"
    expected = {**dataset, "start": start, "length": size}
    if target.exists():
        with closing(connect(target)) as db:
            info = json.loads(db.execute("SELECT data FROM info").fetchone()[0])
            if info["selection"] != expected or info["counts"] != stats(db):
                raise ValueError("Part belongs to another snapshot or batch. Pick a new folder")
            return info
    began = time.monotonic()
    with closing(sqlite3.connect(":memory:")) as db, TemporaryDirectory(dir=folder) as work:
        new_index(db)
        done = 0
        while done < size:
            rows = list(islice(cursor, min(4096, size - done)))
            if not rows:
                raise ValueError("Truncated input")
            fill(db, rows, done + 1)
            done += len(rows)
        db.execute("INSERT INTO words(words) VALUES('optimize')")
        db.execute("INSERT INTO words(words) VALUES('integrity-check')")
        db.execute("CREATE UNIQUE INDEX ids ON docs(ref)")
        info = {"selection": expected, "counts": stats(db), "file": target.name}
        if info["counts"]["records"] != size:
            raise ValueError("Index row count differs from the input")
        db.execute("INSERT INTO info VALUES(?)", (json.dumps(info),))
        db.commit()
        tmp = Path(work) / target.name
        db.execute("VACUUM INTO ?", (str(tmp),))
        tmp.chmod(0o600)
        target.hardlink_to(tmp)
    print(target.name, size, target.stat().st_size, round(time.monotonic() - began, 1), flush=True)
    return info


def pubmed_part(task):
    path, folder, start, size, dataset = task
    with warehouse(path, "pubmed") as db:
        if db.execute("SELECT id FROM snapshot").fetchone()[0] != dataset["snapshot"]:
            raise ValueError("The PubMed snapshot changed")
        if (folder / f"{start:010d}.sqlite3").exists():
            return build_part(None, folder, start, size, dataset)
        db.execute(
            f"""SELECT pmid, year, title, journal, abstract, {FLAG}, false, NULL
                FROM articles WHERE rowid >= ? AND rowid < ?""",
            [start, start + size],
        )
        return build_part(iter(db.fetchone, None), folder, start, size, dataset)


def arxiv_parts(path, folder, dataset, batch):
    # Stream one pass over the view. On resume, compare every ID already indexed.
    # A changed scan order must never silently skip or repeat papers at a part boundary.
    with warehouse(path, "arxiv") as db:
        reader = db.sql("""
            SELECT arxiv_id, year(submitted), title, primary_category,
                   abstract, false, coalesce(has_text, false), citation_count
            FROM papers
        """).to_arrow_reader(4096)
        rows = (
            row
            for group in reader
            for row in zip(*(col.to_pylist() for col in group.columns), strict=True)
        )
        for start in range(0, dataset["size"], batch):
            size = min(batch, dataset["size"] - start)
            target = folder / f"{start:010d}.sqlite3"
            if target.exists():
                with closing(connect(target)) as index:
                    for (ref,) in index.execute("SELECT ref FROM docs ORDER BY id"):
                        if next(rows, (None,))[0] != ref:
                            raise ValueError("Catalog order changed. Build a fresh index")
            yield build_part(rows, folder, start, size, dataset)
        if next(rows, None):
            raise ValueError("Unexpected arXiv input size")


def build(source, path, folder, *, batch=400_000, workers=1):
    if batch < 1 or workers < 1:
        raise ValueError("Use positive batch and worker counts")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / "manifest.json"
    if target.exists():
        raise FileExistsError("A finished index exists. Use another folder")
    dataset = describe(source, path)
    print(json.dumps(dataset), flush=True)
    if source == "pubmed":
        tasks = [
            (path, folder, pos, min(batch, dataset["size"] - pos), dataset)
            for pos in range(0, dataset["size"], batch)
        ]
        if workers == 1:
            parts = list(map(pubmed_part, tasks))
        else:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                parts = list(pool.map(pubmed_part, tasks))
    else:
        parts = list(arxiv_parts(path, folder, dataset, batch))
    totals = {k: sum(p["counts"][k] for p in parts) for k in parts[0]["counts"]}
    if totals["records"] != dataset["size"] or dataset != describe(source, path):
        raise ValueError("Snapshot changed during the build")
    for part in parts:
        part["bytes"] = (folder / part["file"]).stat().st_size
    manifest = {**dataset, "counts": totals, "parts": parts}
    with TemporaryDirectory(dir=folder) as work:
        manifest_path = Path(work) / target.name
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        manifest_path.chmod(0o600)
        target.hardlink_to(manifest_path)
    return totals


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["pubmed", "arxiv"])
    parser.add_argument("database", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--batch", type=int, default=400_000)
    parser.add_argument("--workers", type=int, default=1, help="PubMed workers, one per batch")
    args = parser.parse_args()
    print(build(args.source, args.database, args.folder, batch=args.batch, workers=args.workers))


if __name__ == "__main__":
    main()
