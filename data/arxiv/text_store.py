"""Copy a pinned Markdown release to private R2 and index individual rows."""

import hashlib
import io
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from text_source import REVISION, fetch

PREFIX = f"keep/arxiv/markdown/v1/{REVISION[:12]}/"
INDEX = "locator.parquet"
MANIFEST = "manifest.json"


def preflight(store, prefix=PREFIX):
    """Require the retention namespace and reject overlapping expiration rules."""
    if not prefix.startswith("keep/") or not prefix.endswith("/"):
        raise ValueError("Expected a folder under keep/")
    config = store.client.get_bucket_lifecycle_configuration(Bucket=store.bucket)
    for rule in config["Rules"]:
        if rule.get("Status") != "Enabled" or "Expiration" not in rule:
            continue
        f = rule.get("Filter", {"Prefix": rule.get("Prefix", "")})
        match = f.get("Prefix", f.get("And", {}).get("Prefix", ""))
        if prefix.startswith(match) or match.startswith(prefix):
            raise ValueError("An expiration rule overlaps the Markdown release")


def inventory(store, parts):
    preflight(store)
    expected = {PREFIX + "papers/" + p.name for p in parts} | {PREFIX + INDEX, PREFIX + MANIFEST}
    pages = store.client.get_paginator("list_objects_v2")
    entries = {
        o["Key"]: o
        for page in pages.paginate(Bucket=store.bucket, Prefix=PREFIX)
        for o in page.get("Contents", [])
    }
    if entries.keys() - expected:
        raise ValueError("Unexpected objects under the pinned release")
    if PREFIX + MANIFEST in entries and entries.keys() != expected:
        raise ValueError("Published release has missing objects")
    for p in parts:
        rec = entries.get(PREFIX + "papers/" + p.name)
        if rec and rec["Size"] != p.size:
            raise ValueError(f"Conflicting object length for {p.name}")
    return entries


def verify_head(h, size, sha, md5, *, revision=REVISION):
    if (
        h["ContentLength"] != size
        or h["ETag"].strip('"') != md5
        or h["Metadata"].get("sha256") != sha
        or h["Metadata"].get("source-revision") != revision
        or h.get("Expiration")
        or h.get("ResponseMetadata", {}).get("HTTPHeaders", {}).get("x-amz-expiration")
    ):
        raise ValueError("Unexpected object content, source or expiration")


def put(store, name, buf, sha, md5, *, prefix=PREFIX, revision=REVISION):
    if (
        not prefix.startswith("keep/")
        or not prefix.endswith("/")
        or ".." in name
        or name.startswith("/")
    ):
        raise ValueError("Invalid durable path")
    key = prefix + name
    buf.seek(0)
    size = buf.getbuffer().nbytes
    head = store.put_verified(
        key,
        buf,
        size,
        md5,
        ContentType="application/json"
        if name.endswith(".json")
        else "application/vnd.apache.parquet",
        Metadata={"sha256": sha, "source-revision": revision},
    )
    verify_head(head, size, sha, md5, revision=revision)


def locator(buf, part, md5):
    """Read every text value once, retaining only its position and size."""
    f = pq.ParquetFile(pa.BufferReader(buf.getbuffer()), page_checksum_verification=True)
    segment, year, _ = part.name.split("/")
    if f.metadata.num_rows < 1 or f.metadata.num_rows > 100_000:
        raise ValueError(f"Unexpected number of records in {part.name}")
    rows = []
    for i in range(f.num_row_groups):
        columns = ["arxiv_id", "division", "year", "word_count", "text"]
        pos = 0
        for b in f.iter_batches(row_groups=[i], columns=columns, batch_size=64, use_threads=False):
            ids, divisions, years, words, texts = (b.column(k) for k in columns)
            if (
                ids.null_count
                or pc.min(pc.utf8_length(ids)).as_py() == 0
                or divisions.null_count
                or not pc.all(pc.equal(divisions, segment)).as_py()
                or years.null_count
                or not pc.all(pc.equal(years, int(year))).as_py()
            ):
                raise ValueError(f"Unexpected IDs or partitions in {part.name}")
            rows.append(
                pa.record_batch(
                    {
                        "arxiv_id": ids,
                        "part": pa.repeat(part.name, len(ids)),
                        "row_group": pa.repeat(pa.scalar(i, pa.int32()), len(ids)),
                        "row_index": pa.array(range(pos, pos + len(ids)), type=pa.int32()),
                        "word_count": words,
                        "text_bytes": pc.binary_length(texts),
                    }
                )
            )
            pos += len(ids)
        if pos != f.metadata.row_group(i).num_rows:
            raise ValueError("Row group count mismatch")
    return pa.Table.from_batches(rows).replace_schema_metadata(
        {
            "source-sha256": part.sha256,
            "source-md5": md5,
            "source-name": part.name,
        }
    )


def segment_path(folder, part):
    return folder / "pieces" / (part.sha256 + ".parquet")


def transfer(store, folder, part, present, download=fetch):
    name = "papers/" + part.name
    key = PREFIX + name
    target = segment_path(folder, part)
    if present:
        head = store.client.head_object(Bucket=store.bucket, Key=key)
        md5 = present["ETag"].strip('"')
        verify_head(head, part.size, part.sha256, md5)
        if target.is_file():
            meta = pq.read_schema(target).metadata
            if (
                meta[b"source-md5"].decode() != md5
                or meta[b"source-sha256"].decode() != part.sha256
            ):
                raise ValueError("Mismatched local locator")
            return False
        # Resume on another machine using the verified private copy.
        obj = store.client.get_object(Bucket=store.bucket, Key=key)
        with obj["Body"] as stream:
            buf = io.BytesIO(stream.read(part.size + 1))
        if hashlib.sha256(buf.getbuffer()).hexdigest() != part.sha256:
            raise ValueError("Restored content differs from pinned source")
    else:
        buf = download(part)
    with buf:
        md5 = hashlib.md5(buf.getbuffer()).hexdigest()
        ids = locator(buf, part, md5)
        if not present:
            put(store, name, buf, part.sha256, md5)
        else:
            verify_head(head, part.size, part.sha256, md5)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        cache = Path(tmp) / "piece"
        pq.write_table(ids, cache, compression="zstd")
        cache.replace(target)
    return not present


def transfer_parts(store, folder, parts, workers=2, download=fetch):
    if not parts or not 1 <= workers <= 3:
        raise ValueError("Expected files and one to three workers")
    entries = inventory(store, parts)
    created = count = nbytes = 0
    print(f"{len(parts)} files, {len(entries)} existing objects", flush=True)
    with ThreadPoolExecutor(workers) as pool:
        tasks = {
            pool.submit(
                transfer, store, folder, p, entries.get(PREFIX + "papers/" + p.name), download
            ): p
            for p in parts
        }
        try:
            for task in as_completed(tasks):
                p = tasks[task]
                created += int(task.result())
                nbytes += p.size
                count += 1
                if count % 10 == 0 or count in (1, len(parts)):
                    print(
                        f"{count}/{len(parts)} verified, {nbytes:,} bytes, {created} new",
                        flush=True,
                    )
        except BaseException:
            for task in tasks:
                task.cancel()
            raise
    return created
