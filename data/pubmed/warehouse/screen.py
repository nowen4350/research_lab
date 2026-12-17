"""Screen observational papers and count distinct incoming PMID references in one pass."""

import hashlib
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from botocore.exceptions import BotoCoreError

from .snapshot import connect
from .storage import PREFIX

COLUMNS = [
    "pmid",
    "event_id",
    "deleted",
    "year",
    "title",
    "abstract",
    "journal",
    "doi",
    "pmc",
    "publication_types",
    "reference_pmids",
]
# A broad retrieval rule. A mention of adjustment is not an assessment of its adequacy.
SCREEN = r"""
    SELECT pmid, year, journal, title, abstract, doi, pmc
    FROM batch
    WHERE year BETWEEN 1990 AND 2020 AND title IS NOT NULL AND abstract IS NOT NULL
      AND NOT list_has_any(publication_types, [
        'Review', 'Systematic Review', 'Meta-Analysis', 'Randomized Controlled Trial',
        'Clinical Trial', 'Retracted Publication', 'Retraction of Publication',
        'Editorial', 'Comment', 'Letter', 'Guideline', 'Practice Guideline'
      ])
      AND NOT regexp_matches(title, 'meta[- ]analysis|systematic review|randomi[sz]ed', 'i')
      AND regexp_matches(abstract,
        'cohort|case[- ]control|observational|retrospective|longitudinal|prospective|' ||
        'population[- ]based|registr(y|ies)|register[- ]based|claims data', 'i')
      AND regexp_matches(abstract,
        'adjust(ed|ment)|multivari(able|ate)|regression|cox model|propensity', 'i')
      AND regexp_matches(abstract,
        'hazard ratios?|odds ratios?|rate ratios?|risk ratios?|relative risks?|' ||
        'incidence ratios?|prevalence ratios?|' ||
        '\b(?-i:a?HR|a?OR|a?RR|IRR)\b[ ,:=]+[0-9]', 'i')
      AND regexp_matches(abstract, '95\s*%|confidence intervals?', 'i')
"""
COUNTS = """
    WITH edges AS (
        SELECT pmid AS citing, unnest(reference_pmids) AS pmid FROM refs
    )
    SELECT e.pmid, count(DISTINCT e.citing)::UINTEGER AS citing_pmids
    FROM edges e SEMI JOIN candidates c USING (pmid)
    WHERE e.citing <> e.pmid GROUP BY e.pmid
"""
RESULT = """
    SELECT pmid, coalesce(citing_pmids, 0)::UINTEGER AS citing_pmids, c.* EXCLUDE (pmid)
    FROM candidates c LEFT JOIN counts USING (pmid)
    ORDER BY citing_pmids DESC, pmid
"""


def read_part(store, part):
    """One whole-object request per immutable part, including a checksum check."""
    for attempt in range(3):
        obj = store.client.get_object(Bucket=store.bucket, Key=PREFIX + part["path"])
        try:
            with obj["Body"] as body:
                data = body.read()
            break
        except (BotoCoreError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if len(data) != part["size"] or hashlib.sha256(data).hexdigest() != part["sha256"]:
        raise ValueError(f"Corrupt Parquet object {part['path']}")
    return data


def stream(store, parts):
    # Bound bytes in flight. Executor.map without a buffer retains all completed files.
    pending = deque()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for part in parts:
            pending.append(pool.submit(read_part, store, part))
            if len(pending) == 3:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()


def screen(db, chunks, parts, expected):
    start = time.monotonic()
    references = []
    live = total = 0
    # Visit delta parts newest-first. Each compacted part has one winner per PMID.
    db.execute("CREATE TEMP TABLE changed(pmid BIGINT PRIMARY KEY)")
    for i, (part, data) in enumerate(zip(parts, chunks, strict=True), 1):
        table = pq.read_table(pa.BufferReader(data), columns=COLUMNS, use_threads=False)
        if table.num_rows != part["rows"]:
            raise ValueError("Part row count mismatch")
        db.register("incoming", table)
        db.execute("""CREATE OR REPLACE TEMP VIEW batch AS
            SELECT a.* FROM incoming a ANTI JOIN changed d USING (pmid) WHERE NOT deleted""")
        if i == 1:
            db.execute(f"CREATE TEMP TABLE candidates AS {SCREEN}")
        else:
            db.execute(f"INSERT INTO candidates {SCREEN}")
        refs = db.sql("SELECT pmid, reference_pmids FROM batch").to_arrow_table()
        references.append(refs)
        live += refs.num_rows
        total += len(data)
        if part["delta"]:
            db.execute("INSERT OR IGNORE INTO changed SELECT pmid FROM incoming")
        db.execute("DROP VIEW batch")
        db.unregister("incoming")
        if i == 1 or i % 10 == 0 or i == len(parts):
            hits = db.sql("SELECT count(*) FROM candidates").fetchall()[0][0]
            print(
                f"{i}/{len(parts)} parts, {total} bytes, {live} live, {hits} hits, "
                f"{time.monotonic() - start:.1f}s",
                flush=True,
            )
    if live != expected or not live:
        raise ValueError(f"Screen saw {live} live rows, expected {expected}")
    if not db.sql("SELECT count(*) FROM candidates").fetchall()[0][0]:
        raise ValueError("No eligible studies")
    # Each live citing PMID occurs in exactly one partition. Distinct counts
    # therefore add across parts, without a global 444-million-edge join.
    db.execute("CREATE TEMP TABLE partial_counts(pmid BIGINT, citing_pmids UINTEGER)")
    while references:
        db.register("refs", references.pop())
        db.execute(f"INSERT INTO partial_counts {COUNTS}")
        db.unregister("refs")
    db.execute("""CREATE TEMP TABLE counts AS
        SELECT pmid, sum(citing_pmids)::UINTEGER AS citing_pmids
        FROM partial_counts GROUP BY pmid""")
    print(f"Counted links in {time.monotonic() - start:.1f}s", flush=True)


def write_studies(table, path: Path):
    """Keep the common >=100 filter within its own Parquet row groups."""
    if not table.num_rows:
        raise ValueError("No eligible studies")
    citation = table.column("citing_pmids")
    if (
        citation.null_count
        or pc.any(pc.less(citation.slice(0, len(citation) - 1), citation.slice(1))).as_py()
    ):
        raise ValueError("Unsorted citation counts")
    boundary = pc.sum(pc.greater_equal(citation, 100)).as_py()
    with pq.ParquetWriter(path, table.schema, compression="zstd") as writer:
        if boundary:
            writer.write_table(table.slice(0, boundary), row_group_size=32768)
        if boundary < table.num_rows:
            writer.write_table(table.slice(boundary), row_group_size=65536)


def build(store, manifest, path: Path):
    parts = sorted(manifest["parts"], key=lambda p: p["last"], reverse=True)
    with connect(None) as db:
        screen(db, stream(store, parts), parts, manifest["stats"]["articles"])
        write_studies(db.sql(RESULT).to_arrow_table(), path)
        print(
            db.read_parquet(str(path))
            .aggregate(
                "count(*) as studies, count(distinct pmid) as unique_pmids, "
                "countif(citing_pmids>=100) as well_cited, max(citing_pmids) as most"
            )
            .fetchall()[0],
            flush=True,
        )
