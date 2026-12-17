"""Turn one ordered set of NLM events into immutable live Parquet and a manifest."""

import hashlib
import json
import os
import re
import time
from itertools import batched
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from .acquire import Source, atomic, encode, hash_file
from .records import STRIDE
from .stage import RECIPE, stage

PART_FILES = 8
CREDIT = (
    "Source: U.S. National Library of Medicine (NLM), PubMed. "
    "This private snapshot may not reflect the latest NLM data. "
    "Some abstracts may be protected by copyright."
)


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def source(row):
    return Source(row["section"], row["name"])


def validate(rows, sample):
    if not rows:
        raise ValueError("No NLM inputs")
    epoch = source(rows[0]).epoch
    last = 0
    updating = False
    for row in rows:
        file = source(row)
        if file.epoch != epoch or file.number <= last or (not sample and file.number != last + 1):
            raise ValueError(f"Sequence error before {file.name}")
        if file.section == "baseline" and updating:
            raise ValueError("Baseline after update")
        if file.section == "updatefiles":
            if last == 0:
                raise ValueError("Updates need a baseline")
            updating = True
        if not re.fullmatch("[a-f0-9]{32}", row["md5"]) or row["size"] <= 0:
            raise ValueError(f"Bad source identity for {file.name}")
        last = file.number


def connect(root, database=":memory:", *, offline=False):
    # Per connection. Arrow and Python allocations need headroom outside this pool.
    memory = int(os.environ.get("PUBMED_MEMORY_GIB", "12"))
    if memory < 1:
        raise ValueError("PUBMED_MEMORY_GIB must be a positive integer")
    if root is not None:
        (root / "tmp").mkdir(parents=True, exist_ok=True)
    db = duckdb.connect(
        str(database),
        read_only=offline,
        config={
            "enable_external_access": not offline,
            "threads": 3,
            "memory_limit": f"{memory}GiB",
            "temp_directory": str(root / "tmp") if root is not None else "",
            "max_temp_directory_size": "60GB",
        },
    )
    db.execute("SET enable_progress_bar = false")
    return db


def sql_string(value):
    return "'" + str(value).replace("'", "''") + "'"


def views(db, base, parts, *, pending=None):
    # Only the immutable paths named by this manifest can participate.
    pending = pending or {}
    paths = [pending.get(p["path"], base + p["path"]) for p in parts]
    db.read_parquet(paths, hive_partitioning=False).create_view("source_events", replace=True)
    delta = [path for path, p in zip(paths, parts, strict=True) if p["delta"]]
    live = "SELECT a.* FROM source_events a"
    if delta:
        db.read_parquet(delta, hive_partitioning=False).create_view("changes", replace=True)
        live += """ ANTI JOIN (
            SELECT pmid, max(event_id) latest FROM changes GROUP BY pmid
        ) d ON a.pmid = d.pmid AND a.event_id < d.latest"""

    db.execute(f"""CREATE OR REPLACE VIEW articles AS
        SELECT * EXCLUDE (deleted), event_id // {STRIDE} AS file_number
        FROM ({live}) WHERE NOT deleted""")
    article_views(db)


def article_views(db):
    """Shared relations over the live articles, stored or virtual."""
    db.execute("""
        CREATE OR REPLACE VIEW abstracts AS
            SELECT pmid, abstract FROM articles WHERE abstract IS NOT NULL;
        CREATE OR REPLACE VIEW authors AS
            SELECT pmid, position, person.* FROM (
                SELECT pmid, generate_subscripts(authors, 1) AS position, unnest(authors) AS person
                FROM articles
            );
        CREATE OR REPLACE VIEW affiliations AS
            SELECT pmid, position, unnest(affiliations) AS affiliation FROM authors;
        CREATE OR REPLACE VIEW mesh AS
            SELECT pmid, heading.* FROM (SELECT pmid, unnest(mesh) AS heading FROM articles);
        CREATE OR REPLACE VIEW citations AS
            SELECT pmid, unnest(reference_pmids) AS cited_pmid FROM articles;
        CREATE OR REPLACE VIEW publication_types AS
            SELECT pmid, unnest(publication_types) AS publication_type FROM articles;
    """)


def summary(db, *, native=False):
    if native:
        # A combined distinct aggregation and Zstd scan can exhaust the 12 GiB
        # no-spill pool. Complete each aggregate before starting the next.
        count, abstracts, event_hash = db.sql("""
            SELECT count(*), count(abstract), bit_xor(hash(pmid, event_id))
            FROM articles""").fetchall()[0]
        journals = db.sql("SELECT count(DISTINCT journal) FROM articles").fetchall()[0][0]
        unique = db.sql("SELECT count(DISTINCT pmid) FROM articles").fetchall()[0][0]
    else:
        # Keep a single projected scan when the source may be remote.
        count, unique, abstracts, journals, event_hash = db.execute("""
            SELECT count(*), count(DISTINCT pmid), count(abstract), count(DISTINCT journal),
                   bit_xor(hash(pmid, event_id))
            FROM articles""").fetchall()[0]
    if not count or count != unique:
        raise ValueError(f"Invalid live table: {count} records for {unique} PMIDs")
    return dict(articles=count, abstracts=abstracts, journals=journals, event_hash=event_hash)


def compact(db, root, paths, rows, delta):
    db.read_parquet(paths).create_view("events", replace=True)
    # Keep the last operation per PMID, including deletes in subsequent increments.
    # Materialize just obsolete event numbers, never the full XML-derived records.
    db.execute("""CREATE TEMP TABLE obsolete AS
        WITH revised AS (
            SELECT pmid, max(event_id) latest FROM events GROUP BY pmid HAVING count(*) > 1
        )
        SELECT event_id FROM events JOIN revised USING (pmid)
        WHERE event_id <> latest ORDER BY event_id""")
    raw_count, deletes = db.execute("SELECT count(*), countif(deleted) FROM events").fetchall()[0]
    superseded = db.execute("SELECT count(*) FROM obsolete").fetchall()[0][0]
    print(f"{raw_count} events, {deletes} deletion events, {superseded} superseded", flush=True)
    parts = []
    # An update at the end can supersede any earlier group. Bind checkpoints to
    # the complete input set, including order, before reusing a compacted part.
    run_id = digest(
        [rows, RECIPE, delta, PART_FILES, duckdb.__version__, hash_file(Path(__file__))]
    )
    checkpoints = root / "cache" / "compact" / run_id
    folder = root / "parts"
    folder.mkdir(exist_ok=True)
    start = time.monotonic()
    for group in batched(zip(paths, rows, strict=True), PART_FILES):
        lo = source(group[0][1]).number
        hi = source(group[-1][1]).number
        checkpoint = checkpoints / f"{lo}-{hi}.json"
        if checkpoint.exists():
            saved = json.loads(checkpoint.read_bytes())
            if saved:
                check_parts(root, [saved], verify=True)
                parts.append(saved)
            print(f"Reused part {lo}-{hi}", flush=True)
            continue
        db.read_parquet([p for p, _ in group]).create_view("block", replace=True)
        skip = "" if delta else "AND NOT deleted"
        temp = folder / f"{lo}-{hi}.part"
        db.execute(f"""COPY (
            SELECT b.* FROM block b ANTI JOIN (
                SELECT event_id FROM obsolete
                WHERE event_id BETWEEN {lo * STRIDE} AND {(hi + 1) * STRIDE - 1}
            ) USING (event_id)
            WHERE true {skip}
        ) TO {sql_string(temp)} (FORMAT parquet, COMPRESSION zstd,
                                   COMPRESSION_LEVEL 5, ROW_GROUP_SIZE 32768)""")
        count = pq.ParquetFile(temp).metadata.num_rows
        if count:
            sha = hash_file(temp)
            path = folder / f"{sha}.parquet"
            temp.replace(path)
            parts.append(
                dict(
                    path="parts/" + path.name,
                    size=path.stat().st_size,
                    md5=hash_file(path, "md5"),
                    sha256=sha,
                    rows=count,
                    first=lo,
                    last=hi,
                    delta=delta,
                )
            )
        else:
            temp.unlink()
        atomic(checkpoint, encode(parts[-1] if count else None))
        print(f"Part {lo}-{hi} {count} rows after {time.monotonic() - start:.1f}s", flush=True)
    if not parts:
        raise ValueError("No Parquet output")
    return parts


def name(manifest):
    return (
        f"{manifest['scope']}-{source(manifest['sources'][-1]).name[:-7]}-{digest(manifest)[:16]}"
    )


def current(root, scope):
    pointer = root / f"{scope}.current"
    if not pointer.exists():
        return None
    key = pointer.read_text().strip()
    if not re.fullmatch(scope + r"-pubmed\d{2}n\d{4,}-[0-9a-f]{16}", key):
        raise ValueError("Invalid snapshot pointer")
    manifest = json.loads((root / "snapshots" / f"{key}.json").read_bytes())
    if name(manifest) != key:
        raise ValueError("Snapshot digest mismatch")
    return manifest


def check_parts(root, parts, verify=False):
    for part in parts:
        path = root / part["path"]
        if path.stat().st_size != part["size"] or (verify and hash_file(path) != part["sha256"]):
            raise ValueError(f"Invalid part {path}")


def build(root: Path, scope: str, workers=3):
    root = root.resolve()
    rows = json.loads((root / f"{scope}-sources.json").read_bytes())
    validate(rows, scope == "sample")
    parent = current(root, scope)
    offset = 0
    if parent:
        if parent["recipe"] != RECIPE:
            raise ValueError("Parser changed. Use a fresh warehouse root for a rebuild.")
        offset = len(parent["sources"])
        if parent["sources"] != rows[:offset]:
            raise ValueError("Source history changed. Use a new root for a new annual baseline.")
        check_parts(root, parent["parts"])
        if len(rows) == offset:
            print(f"Unchanged {name(parent)}, 0 new files")
            return parent
    manifest = assemble(root, scope, rows[offset:], parent, workers)
    install(root, manifest)
    return manifest


def assemble(root, scope, added, parent, workers, *, store=None):
    """Combine new files with an immutable local or R2 parent, before publication."""
    paths = stage(root, added, workers)
    parts = list(parent["parts"]) if parent else []
    with connect(None if store else root) as db:
        new = compact(db, root, paths, added, bool(parent))
        parts.extend(new)
        if store:
            store.attach(db)
            pending = {p["path"]: str(root / p["path"]) for p in new}
            views(db, store.base, parts, pending=pending)
        else:
            views(db, f"{root}/", parts)
        stats = summary(db)
    return dict(
        scope=scope,
        credit=CREDIT,
        schema=1,
        recipe=RECIPE,
        sources=[*(parent["sources"] if parent else []), *added],
        parts=parts,
        stats=stats,
        parent=name(parent) if parent else None,
    )


def install(root, manifest):
    key = name(manifest)
    scope = manifest["scope"]
    with connect(root, root / f"{scope}.duckdb") as db:
        db.begin()
        views(db, f"{root}/", manifest["parts"])
        db.execute(
            "CREATE OR REPLACE TABLE snapshot AS SELECT ? AS id, ? AS credit",
            [key, manifest.get("credit", CREDIT)],
        )
        db.commit()
    atomic(root / "snapshots" / f"{key}.json", encode(manifest))
    atomic(root / f"{scope}.current", (key + "\n").encode())
    print(key, manifest["stats"], flush=True)
