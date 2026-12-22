"""Check the discovery snapshot without publishing individual hits or full text."""

import argparse
import hashlib
from pathlib import Path

import duckdb
from ledger import HERE, read


def check(root):
    paths = sorted(map(str, (root / "papers").glob("*/*/*.parquet")))
    if len(paths) != 869:
        raise ValueError("Expected 869 Markdown shards")
    expected = read("reading.json")
    with duckdb.connect(config={"threads": 3, "memory_limit": "4GiB", "temp_directory": ""}) as db:
        n = db.execute("SELECT count(*) FROM read_parquet(?)", [paths]).fetchone()[0]
        hits = db.execute((HERE / "paper-query.sql").read_text(), [paths]).fetchall()
        if n != 1730536 or len(hits) != 893:
            raise ValueError("Changed snapshot or search coverage")
        found = set()
        for key, path in hits:
            if key in expected:
                [(text,)] = db.execute(
                    "SELECT text FROM read_parquet(?) WHERE arxiv_id=?", [path, key]
                ).fetchall()
                if key in found or hashlib.sha256(text.encode()).hexdigest() != expected[key]:
                    raise ValueError(f"Changed paper {key}")
                found.add(key)
        if not found or found != expected.keys():
            raise ValueError("Incomplete reading list")
        print(f"Matched {len(hits)} of {n} metadata rows and verified {len(found)} full texts")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    check(p.parse_args().root)
