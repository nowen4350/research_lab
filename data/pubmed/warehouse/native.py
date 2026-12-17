"""Materialize a checked PubMed snapshot in a self-contained DuckDB database."""

import hashlib
import json
import shutil
import time
from itertools import batched, groupby
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from . import catalog, screen
from .acquire import encode
from .records import SCHEMA, STRIDE
from .snapshot import CREDIT, article_views, check_parts, connect, name, summary
from .storage import PREFIX

GROUP = 8


def live(source):
    return f"""SELECT * EXCLUDE (deleted), event_id // {STRIDE} AS file_number
               FROM {source} WHERE NOT deleted"""


def path(root, scope):
    return root / "native" / f"{scope}.duckdb"


def open_local(root, scope):
    file = path(root, scope)
    if not file.is_file():
        raise ValueError(f"Missing {file}. Run warehouse --root {root} sync first.")
    return connect(None, file, offline=True)


def identity(db):
    rows = db.sql(
        "SELECT id, manifest, loaded FROM snapshot JOIN load_state ON id = target"
    ).fetchall()
    if len(rows) != 1:
        raise ValueError("Missing or inconsistent native snapshot")
    key, raw, loaded = rows[0]
    manifest = json.loads(raw)
    if key != name(manifest) or loaded != len(manifest["parts"]):
        raise ValueError("Native manifest identity mismatch")
    return manifest


def initialize(db, manifest):
    # Derive nested types from the XML boundary. Only the two long text columns
    # benefit consistently from explicit Zstd in the local sample.
    db.register("incoming", pa.Table.from_batches([], schema=SCHEMA))
    fields = db.sql("DESCRIBE " + live("incoming")).fetchall()
    db.unregister("incoming")
    columns = []
    for column, kind, *_ in fields:
        codec = " USING COMPRESSION ZSTD" if column in ("title", "abstract") else ""
        columns.append(f'"{column}" {kind}{codec}')
    db.execute("CREATE TABLE articles (" + ", ".join(columns) + ")")
    article_views(db)
    db.execute(
        """CREATE TABLE load_state AS SELECT ? AS target, ? AS manifest,
           0::INTEGER AS loaded, 0::BIGINT AS remote_bytes""",
        [name(manifest), encode(manifest).decode()],
    )


def ingest(db, root, store, parts):
    """Prefer an intact local part. Keep a missing object in RAM only."""
    transferred = 0
    for remote, items in groupby(parts, lambda p: not (root / p["path"]).is_file()):
        local_or_remote = list(items)
        if remote:
            if not store:
                raise ValueError("Missing local part in offline sync")
            # An Arrow batch reader bounds decompression even for large abstracts.
            for part in local_or_remote:
                data = screen.read_part(store, part)
                with pq.ParquetFile(pa.BufferReader(data)) as parquet:
                    if parquet.metadata.num_rows != part["rows"]:
                        raise ValueError("Remote part row count mismatch")
                    batches = parquet.iter_batches(batch_size=8192, use_threads=False)
                    with pa.RecordBatchReader.from_batches(parquet.schema_arrow, batches) as reader:
                        db.register("incoming", reader)
                        insert(db, part["delta"], part["rows"])
                        db.unregister("incoming")
                transferred += len(data)
                del data
        else:
            check_parts(root, local_or_remote, verify=True)
            paths = [str(root / part["path"]) for part in local_or_remote]
            db.read_parquet(paths, hive_partitioning=False).create_view("incoming")
            insert(db, local_or_remote[0]["delta"], sum(p["rows"] for p in local_or_remote))
            db.execute("DROP VIEW incoming")
    return transferred


def insert(db, delta, expected):
    if delta:
        # A compacted delta has one winner per PMID. Consume a streaming source
        # exactly once. Deletions remove every old child along with the parent.
        db.execute("CREATE TEMP TABLE revisions AS FROM incoming")
        if db.sql("SELECT count(*) FROM revisions").fetchall()[0][0] != expected:
            raise ValueError("Delta row count mismatch")
        db.execute("DELETE FROM articles USING revisions r WHERE articles.pmid = r.pmid")
        db.execute("INSERT INTO articles BY NAME " + live("revisions"))
        db.execute("DROP TABLE revisions")
    else:
        rows = db.execute("INSERT INTO articles BY NAME " + live("incoming")).fetchall()[0][0]
        if rows != expected:
            raise ValueError("Base row count mismatch")


def groups(parts):
    # Every additional delta can supersede a winner from the previous one.
    for delta, entries in groupby(parts, lambda p: p["delta"]):
        yield from batched(entries, 1 if delta else GROUP)


def studies(db, store, manifest, prior_end):
    key = name(manifest)
    obj = catalog.study_path(key)
    size = 0
    if store and store.exists(obj):
        response = store.client.get_object(Bucket=store.bucket, Key=PREFIX + obj)
        with response["Body"] as body:
            data = body.read()
        meta = response["Metadata"]
        size = len(data)
        if (
            meta.get("pubmed-snapshot") != key
            or meta.get("sha256") != hashlib.sha256(data).hexdigest()
            or response["ContentLength"] != size
        ):
            raise ValueError("Study screen integrity check failed")
        db.register("cached_screen", pq.read_table(pa.BufferReader(data), use_threads=False))
        db.execute("CREATE OR REPLACE TABLE studies AS FROM cached_screen")
        db.unregister("cached_screen")
    else:
        # Only search text from newly added live rows. Reuse older candidates
        # whose article still exists with the old file number. Count references
        # afresh because new candidates can be cited by much older papers.
        db.execute(f"CREATE TEMP VIEW batch AS FROM articles WHERE file_number > {prior_end}")
        db.execute("CREATE TEMP TABLE candidates AS " + screen.SCREEN)
        if prior_end:
            db.execute(f"""INSERT INTO candidates BY NAME
                SELECT s.* EXCLUDE (citing_pmids) FROM studies s
                SEMI JOIN (SELECT pmid FROM articles WHERE file_number <= {prior_end}) a
                USING (pmid)""")
        db.execute("CREATE TEMP TABLE partial_counts(pmid BIGINT, citing_pmids UINTEGER)")
        for part in manifest["parts"]:
            lo, hi = int(part["first"]), int(part["last"])
            db.execute(f"""CREATE OR REPLACE TEMP VIEW refs AS
                SELECT pmid, reference_pmids FROM articles
                WHERE file_number BETWEEN {lo} AND {hi}""")
            db.execute("INSERT INTO partial_counts " + screen.COUNTS)
        db.execute("""CREATE TEMP TABLE counts AS
                      SELECT pmid, sum(citing_pmids)::UINTEGER AS citing_pmids
                      FROM partial_counts GROUP BY pmid""")
        db.execute("CREATE OR REPLACE TABLE studies AS " + screen.RESULT)
    count, distinct, high = db.sql("""SELECT count(*), count(DISTINCT pmid),
                  countif(citing_pmids>=100) FROM studies""").fetchall()[0]
    if count != distinct or (size and not count):
        raise ValueError("Invalid study PMIDs")
    print(f"Studies {count}, cited by 100+ PMIDs {high}, R2 study bytes {size}", flush=True)
    return size


def finish(db, store, manifest, prior_end):
    if summary(db, native=True) != manifest["stats"]:
        raise ValueError("Native live rows disagree with manifest")
    size = studies(db, store, manifest, prior_end)
    db.execute("DROP TABLE IF EXISTS reported_intervals")
    db.execute("DROP TABLE IF EXISTS interval_cache")
    db.execute(
        """CREATE OR REPLACE TABLE snapshot AS SELECT ? AS id, ? AS credit,
               true AS has_studies, ? AS study_recipe, ?::BIGINT AS study_remote_bytes""",
        [name(manifest), manifest.get("credit", CREDIT), catalog.study_path(name(manifest)), size],
    )
    if identity(db) != manifest:
        raise ValueError("Wrong native snapshot")


def load(db, root, store, manifest, offset, *, initial):
    start = time.monotonic()
    parts = manifest["parts"]
    for group in groups(parts[offset:]):
        if initial:
            db.begin()
        received = ingest(db, root, store, group)
        offset += len(group)
        db.execute(
            "UPDATE load_state SET loaded = ?, remote_bytes = remote_bytes + ?",
            [offset, received],
        )
        if initial:
            db.commit()
            db.execute("CHECKPOINT")
        print(
            f"{offset}/{len(parts)} parts, R2 part bytes this batch {received}, "
            f"{time.monotonic() - start:.1f}s",
            flush=True,
        )


def sync(root: Path, manifest, store=None):
    """Checkpoint first load off to the side. Update an installed copy atomically."""
    scope = manifest["scope"]
    key = name(manifest)
    file = path(root, scope)
    file.parent.mkdir(parents=True, exist_ok=True)
    initial = not file.exists()
    target = file.with_name(f"{key}.building.duckdb") if initial else file
    offset = 0
    prior_end = 0
    if not initial:
        with open_local(root, scope) as db:
            old = identity(db)
            saved = db.sql("SELECT study_recipe FROM snapshot").fetchall()[0][0]
            if old == manifest and saved == catalog.study_path(key):
                print(f"Unchanged {key}, 0 parts read, 0 study bytes, no writes")
                return
            offset = len(old["parts"])
            if (
                old["recipe"] != manifest["recipe"]
                or old["sources"] != manifest["sources"][: len(old["sources"])]
                or old["parts"] != manifest["parts"][:offset]
                or any(not p["delta"] for p in manifest["parts"][offset:])
            ):
                raise ValueError("Native history diverged. Choose a fresh root.")
            if saved == catalog.study_path(name(old)):
                prior_end = int(old["parts"][-1]["last"])
    resume = initial and target.exists()
    with connect(None, target) as db:
        if initial:
            if resume:
                prior, offset = db.sql("SELECT target, loaded FROM load_state").fetchall()[0]
                if prior != key or not 0 <= offset <= len(manifest["parts"]):
                    raise ValueError("Invalid native checkpoint")
            else:
                db.begin()
                initialize(db, manifest)
                db.commit()
        remaining = sum(p["size"] for p in manifest["parts"][offset:])
        if shutil.disk_usage(root).free < remaining * 3 + 5 * 1024**3:
            raise OSError("Insufficient room for native load")
        if not initial:
            db.begin()
            db.execute(
                "UPDATE load_state SET target = ?, manifest = ?, remote_bytes = 0",
                [key, encode(manifest).decode()],
            )
        load(db, root, store, manifest, offset, initial=initial)
        if initial:
            db.begin()
        finish(db, store, manifest, prior_end)
        db.commit()
        db.execute("CHECKPOINT")
    if initial:
        target.rename(file)
    print(f"Native {key} at {file}, {file.stat().st_size} bytes", flush=True)
