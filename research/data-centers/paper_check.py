"""Check the discovery snapshot without publishing individual hits or full text."""

import argparse
import hashlib
from pathlib import Path

import duckdb
from ledger import HERE, read


def check(root, *, turbines=False, equipment=False):
    query, reading, count = (
        ("turbine-query.sql", "turbine-reading.json", 17)
        if turbines
        else ("paper-query.sql", "reading.json", 893)
    )
    if equipment:
        query, reading, count = "equipment-query.sql", "equipment-reading.json", 11
    paths = sorted(map(str, (root / "papers").glob("*/*/*.parquet")))
    if len(paths) != 869:
        raise ValueError("Expected 869 Markdown shards")
    expected = read(reading)
    with duckdb.connect(config={"threads": 3, "memory_limit": "4GiB", "temp_directory": ""}) as db:
        n = db.execute("SELECT count(*) FROM read_parquet(?)", [paths]).fetchone()[0]
        hits = db.execute((HERE / query).read_text(), [paths]).fetchall()
        if n != 1730536 or len(hits) != count:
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
    scope = p.add_mutually_exclusive_group()
    scope.add_argument("--turbines", action="store_true")
    scope.add_argument("--equipment", action="store_true")
    args = p.parse_args()
    check(args.root, turbines=args.turbines, equipment=args.equipment)
