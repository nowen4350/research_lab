"""Publish the private Markdown archive with a small, independently restorable locator."""

import argparse
import hashlib
import io
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.exceptions import BotoCoreError, ClientError
from text_source import PAPERS, REPO, REVISION, Part, listing, validate
from text_store import (
    INDEX,
    MANIFEST,
    PREFIX,
    inventory,
    preflight,
    put,
    segment_path,
    transfer_parts,
    verify_head,
)

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[1] / ".local/arxiv" / f"markdown-{REVISION[:12]}"
LIMIT = 30_000_000_000


def hashes(data):
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "md5": hashlib.md5(data).hexdigest(),
    }


def inspect(index, parts):
    """Count coverage from the finished locator, including any empty extractions."""
    with duckdb.connect(config={"threads": 2, "memory_limit": "1GiB", "temp_directory": ""}) as db:
        db.read_parquet(str(index)).create_view("texts")
        positions = db.execute("""
            WITH groups AS (
                SELECT part, row_group, count(*) AS n,
                       min(row_index) = 0 AND max(row_index) + 1 = count(*)
                         AND count(DISTINCT row_index) = count(*) AS complete
                FROM texts GROUP BY part, row_group
            )
            SELECT part, sum(n) FROM groups GROUP BY part
            HAVING bool_and(complete) AND min(row_group) = 0 AND max(row_group) + 1 = count(*)
        """).fetchall()
        if dict(positions) != {key: row["rows"] for key, row in parts.items()}:
            raise ValueError("Locator rows differ from expected Parquet positions")
        rows = db.execute("""
            SELECT count(*) AS papers, count(distinct arxiv_id) AS distinct_ids,
                   count(distinct part) AS files, sum(text_bytes) AS text_bytes,
                   sum(word_count) AS words,
                   countif(coalesce(text_bytes,0) = 0) AS empty_texts,
                   countif(coalesce(word_count,0) < 100) AS under_100_words
            FROM texts
        """)
        return dict(zip((c[0] for c in rows.description), rows.fetchall()[0], strict=True))


def assemble(folder, parts, expected=PAPERS):
    """Assemble local position records without reading the paper bodies again."""
    tables, records = [], {}
    for part in parts:
        piece = pq.read_table(segment_path(folder, part), use_threads=False)
        meta = piece.schema.metadata
        if (
            meta[b"source-sha256"].decode() != part.sha256
            or meta[b"source-name"].decode() != part.name
            or piece["part"].unique().to_pylist() != [part.name]
        ):
            raise ValueError(f"Unexpected locator segment for {part.name}")
        records[part.name] = {
            "rows": len(piece),
            "bytes": part.size,
            "sha256": part.sha256,
            "md5": meta[b"source-md5"].decode(),
        }
        tables.append(piece.replace_schema_metadata(None))
    with TemporaryDirectory(dir=folder) as scratch:
        path = Path(scratch) / INDEX
        table = pa.concat_tables(tables).combine_chunks()
        pq.write_table(
            table,
            path,
            row_group_size=32768,
            compression="zstd",
            compression_level=5,
            use_dictionary=["part", "row_group"],
        )
        stats = inspect(path, records)
        if not expected or stats["papers"] != expected or stats["files"] != len(parts):
            raise ValueError("Source row counts differ from the advertised coverage")
        if stats["distinct_ids"] != expected:
            raise ValueError("Duplicate or missing paper identifiers")
        blob = path.read_bytes()
        path.replace(folder / INDEX)
    manifest = {
        "layout": 1,
        "dataset": REPO,
        "revision": REVISION,
        "parts": records,
        "locator": hashes(blob),
        "summary": stats,
    }
    return manifest


def encode(manifest):
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def compare(entries, manifest):
    for path, ref in manifest["parts"].items():
        obj = entries.get(PREFIX + "papers/" + path)
        if not obj or obj["Size"] != ref["bytes"] or obj["ETag"].strip('"') != ref["md5"]:
            raise ValueError(f"Missing or changed R2 file {path}")


def commit(store, folder, parts, expected=PAPERS):
    """Only commit once every uploaded object agrees with the local index."""
    manifest = assemble(folder, parts, expected)
    data = encode(manifest)
    total = sum(p.size for p in parts) + manifest["locator"]["bytes"] + len(data)
    if total > LIMIT:
        raise ValueError("Transfer exceeds the allowed storage budget")
    entries = inventory(store, parts)
    compare(entries, manifest)
    if PREFIX + MANIFEST in entries:
        raise ValueError("This release was already committed. Use --verify.")
    for name, content in ((INDEX, (folder / INDEX).read_bytes()), (MANIFEST, data)):
        h = hashes(content)
        if name == MANIFEST:
            preflight(store)
        put(store, name, io.BytesIO(content), h["sha256"], h["md5"])
    return manifest


def read_manifest(store):
    response = store.client.get_object(Bucket=store.bucket, Key=PREFIX + MANIFEST)
    with response["Body"] as f:
        raw = f.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("Oversized manifest")
    h = hashes(raw)
    verify_head(response, h["bytes"], h["sha256"], h["md5"])
    return json.loads(raw), raw


def listed_parts(manifest):
    if (manifest["dataset"], manifest["revision"], manifest["layout"]) != (REPO, REVISION, 1):
        raise ValueError("Unexpected Markdown release")
    return validate(
        [Part(key, item["bytes"], item["sha256"]) for key, item in manifest["parts"].items()]
    )


def checked_locator(folder):
    manifest = json.loads((folder / MANIFEST).read_bytes())
    listed_parts(manifest)
    if hashes((folder / INDEX).read_bytes()) != manifest["locator"]:
        raise ValueError("Verify the Markdown locator first")
    return manifest


def verify(store, folder):
    """Validate the remote release, restoring only the locator when missing."""
    preflight(store)
    manifest, raw = read_manifest(store)
    parts = listed_parts(manifest)
    entries = inventory(store, parts)
    compare(entries, manifest)
    loc = manifest["locator"]
    if not 0 < loc["bytes"] <= LIMIT - len(raw) - sum(p.size for p in parts):
        raise ValueError("Unexpected locator size")
    head = store.client.head_object(Bucket=store.bucket, Key=PREFIX + INDEX)
    verify_head(head, loc["bytes"], loc["sha256"], loc["md5"])
    store.get_verified(PREFIX + INDEX, folder / INDEX, loc["bytes"], loc["sha256"])
    stats = inspect(folder / INDEX, manifest["parts"])
    if stats != manifest["summary"] or stats["papers"] != PAPERS or stats["distinct_ids"] != PAPERS:
        raise ValueError("Restored locator differs from the manifest")
    with TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / MANIFEST
        path.write_bytes(raw)
        path.replace(folder / MANIFEST)
    return {
        "prefix": PREFIX,
        "objects": len(entries),
        "stored_bytes": sum(e["Size"] for e in entries.values()),
        **stats,
    }


def publish(store, folder, workers):
    parts = listing()
    if PREFIX + MANIFEST not in inventory(store, parts):
        transfer_parts(store, folder, parts, workers)
        commit(store, folder, parts)
    return verify(store, folder)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEFAULT)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true")
    action.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not (args.publish or args.verify):
        parts = listing()
        print(
            json.dumps({"prefix": PREFIX, "files": len(parts), "bytes": sum(p.size for p in parts)})
        )
        return
    sys.path.insert(0, str(HERE.parent / "pubmed"))
    from warehouse.storage import R2, safe_error

    try:
        store = R2()
        info = (
            publish(store, args.folder, args.workers)
            if args.publish
            else verify(store, args.folder)
        )
    except (BotoCoreError, ClientError) as exc:
        parser.error(safe_error(exc))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
