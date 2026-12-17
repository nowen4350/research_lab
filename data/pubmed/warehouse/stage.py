"""Cache one typed Parquet file per source and parser version with atomic receipts."""

import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow
import pyarrow.parquet as pq

from . import records
from .acquire import Source, atomic, encode, hash_file

RECIPE = hash_file(Path(records.__file__)) + ":" + pyarrow.__version__


@dataclass(frozen=True)
class Receipt:
    name: str
    key: str
    output: str
    rows: int
    bytes: int
    cached: bool


def stage_one(root, row):
    source = Source(row["section"], row["name"])
    # The file number determines the event IDs even for identical XML bytes.
    key = hashlib.sha256(encode([RECIPE, source.path, row["md5"]])).hexdigest()
    cache = root / "cache"
    output = cache / "parsed" / f"{key}.parquet"
    receipt = cache / "keys" / f"{key}.json"
    cached = receipt.is_file()
    if cached:
        saved = json.loads(receipt.read_bytes())
        if (
            not output.is_file()
            or output.stat().st_size != saved["bytes"]
            or hash_file(output) != saved["sha256"]
            or pq.ParquetFile(output).metadata.num_rows != saved["rows"]
            or saved["rows"] <= 0
        ):
            raise ValueError(f"Bad cache entry {key} for {source.name}")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        params = {"path": root / "raw" / source.path, "number": source.number, "md5": row["md5"]}
        with TemporaryDirectory(dir=output.parent) as folder:
            tmp = Path(folder) / output.name
            records.write_source(tmp, params)
            rows = pq.ParquetFile(tmp).metadata.num_rows
            if not rows:
                raise ValueError(f"Empty input {source.name}")
            saved = dict(rows=rows, bytes=tmp.stat().st_size, sha256=hash_file(tmp))
            tmp.replace(output)
        atomic(receipt, encode(saved))
    return Receipt(source.name, key, str(output), saved["rows"], saved["bytes"], cached)


def stage(root: Path, rows, workers=3):
    if not rows:
        raise ValueError("No inputs to stage")
    start = time.monotonic()
    hits = total = 0
    paths = []
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("forkserver")) as pool:
        futures = [pool.submit(stage_one, root, row) for row in rows]
        for i, future in enumerate(futures, 1):
            rec = future.result()
            paths.append(rec.output)
            hits += rec.cached
            total += rec.rows
            if i == len(rows) or not rec.cached or i % 100 == 0:
                print(
                    f"Parsed {i}/{len(rows)} {rec.name} {rec.rows} events, {rec.bytes} bytes, "
                    f"{hits} hits, {total} events in {time.monotonic() - start:.1f}s",
                    flush=True,
                )
    return paths


if __name__ == "__main__":
    import sys

    plan = Path(sys.argv[1]).resolve()
    stage(plan.parent, json.loads(plan.read_bytes()))
