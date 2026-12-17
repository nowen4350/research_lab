"""Measure cold R2 reads for identical papers in different physical layouts."""

import io
import json
import re
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pyarrow.parquet as pq

from .scratch import MAX_BYTES
from .snapshot import connect, name, sql_string, views
from .storage import R2, safe_error

ROWS = 65536
LAYOUTS = [(1, 2048), (1, 8192), (4, 8192), (1, 32768), (1, 65536)]


def queries(pmid):
    return {
        "lookup": f"SELECT sum(length(abstract)) FROM {{source}} WHERE pmid = {int(pmid)}",
        "narrow": "SELECT sum(pmid + coalesce(year, 0)) FROM {source}",
        "text": "SELECT countif(contains(lower(abstract), 'adjust')) FROM {source}",
    }


def parse_stats(plan):
    fields = {}
    for key in ("HEAD", "GET"):
        match = re.search(rf"#{key}:\s+(\d+)", plan)
        if not match:
            raise ValueError(f"Missing HTTPFS {key} statistics")
        fields[key] = int(match[1])
    match = re.search(r"\bin:\s+([.0-9]+) (bytes|[KMG]iB)", plan)
    if not match or not fields["GET"]:
        raise ValueError("No measurable transfer")
    scale = {"bytes": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3}
    fields["approx_bytes"] = round(float(match[1]) * scale[match[2]])
    return fields


def measure(store, uris, query, expected):
    # Each measurement gets a new in-memory DB. Verify the aggregate inside
    # EXPLAIN ANALYZE so a second query cannot warm the cache or alter counts.
    source = "read_parquet([" + ", ".join(map(sql_string, uris)) + "])"
    with connect(None) as db:
        store.attach(db)
        start = time.monotonic()
        sql = query.format(source=source)
        plan = db.execute(f"""EXPLAIN ANALYZE
            SELECT CASE WHEN v = {int(expected)} THEN v ELSE error('layout mismatch') END
            FROM ({sql}) t(v)""").fetchall()[0][1]
        return dict(seconds=round(time.monotonic() - start, 3), **parse_stats(plan))


def make_files(db, store, key, run, root, files, group):
    objects = []
    length = ROWS // files
    for i in range(files):
        file = root / f"{files}-{group}-{i}.parquet"
        db.execute(f"""COPY (
            SELECT * EXCLUDE (seq) FROM papers
            WHERE seq BETWEEN {length * i + 1} AND {length * (i + 1)} ORDER BY seq
        ) TO {sql_string(file)} (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE {group})""")
        meta = pq.ParquetFile(file).metadata
        if meta.num_rows != length or file.stat().st_size > MAX_BYTES:
            raise ValueError("Incomplete or oversized benchmark partition")
        with io.BytesIO(file.read_bytes()) as buf:
            uri, expiry = store.put_scratch(buf, 1, key, run=run)
        objects.append(
            dict(
                uri=uri, size=file.stat().st_size, groups=meta.num_row_groups, expires=bool(expiry)
            )
        )
    return objects


def experiment(store):
    run = uuid4()
    key = store.latest("sample")
    manifest = store.manifest(key)
    if key != name(manifest):
        raise ValueError("Wrong benchmark snapshot")
    print(json.dumps(dict(run=run.hex, snapshot=key, rows=ROWS)), flush=True)
    with TemporaryDirectory(dir="/dev/shm", prefix="pubmed-layout-") as root, connect(None) as db:
        store.attach(db)
        db.execute("SET threads=1")
        views(db, store.base, manifest["parts"])
        db.execute(f"""CREATE TEMP TABLE papers AS
            SELECT row_number() OVER (ORDER BY pmid) AS seq, pmid, year, title, abstract, journal
            FROM articles WHERE abstract IS NOT NULL ORDER BY pmid LIMIT {ROWS}""")
        pmid = db.sql(f"SELECT pmid FROM papers WHERE seq={ROWS // 2 + 1}").fetchall()[0][0]
        tests = queries(pmid)
        expected = {
            q: db.sql(sql.format(source="papers")).fetchall()[0][0] for q, sql in tests.items()
        }
        if not all(expected.values()):
            raise ValueError("Empty benchmark reference")
        print(json.dumps(dict(expected=expected, pmid=pmid)), flush=True)
        inputs = {}
        for files, group in LAYOUTS:
            objects = make_files(db, store, key, run, Path(root), files, group)
            label = f"{files}x{group}"
            print(json.dumps(dict(layout=label, objects=objects)), flush=True)
            inputs[label] = [obj["uri"] for obj in objects]
    for trial in range(2):
        for label in list(inputs) if trial == 0 else list(reversed(inputs)):
            for test, query in tests.items():
                stats = measure(store, inputs[label], query, expected[test])
                print(json.dumps(dict(layout=label, query=test, trial=trial, **stats)), flush=True)


if __name__ == "__main__":
    try:
        experiment(R2())
    except Exception as exc:
        raise SystemExit(safe_error(exc)) from None
