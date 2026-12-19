"""Bind exactly the named local funding files to in-memory DuckDB views."""

import argparse
import json
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.csv as csv

from data.funding import extract, sources


def register(db, cache, manifests, *, deep=True, projection=None):
    parts = {}
    identities = {}
    for path in manifests:
        lock = sources.validate(json.loads(path.read_bytes()))
        if parts.keys() & lock["sources"].keys() or path.name in identities:
            raise ValueError("Repeated funding source or manifest")
        parts.update(lock["sources"])
        identities[path.name] = sources.identity(lock)
    tables = extract.paths({"format": 1, "sources": parts}, cache, deep=deep, projection=projection)
    for name, files in tables.items():
        table = db.read_parquet(files, hive_partitioning=False)
        if name == "actions":
            table = table.project(extract.ACTION_VIEW)
        table.create_view(name)
    return identities


def nearby(lock, year):
    """Only use complete, non-overlapping Treasury years on either side."""
    sources.validate(lock)
    required = {(year - 1, "All"), (year + 1, "All")}
    selected = {k: v for k, v in lock["sources"].items() if sources.identify(k) in required}
    if len(selected) != 2:
        raise ValueError("Need complete Treasury files on both sides")
    return {"format": 1, "sources": selected}


def register_years(db, data):
    if not data:
        raise ValueError("No PubMed records found")
    table = csv.read_csv(
        pa.BufferReader(data),
        read_options=csv.ReadOptions(column_names=["pmid", "pub_year"]),
        parse_options=csv.ParseOptions(delimiter="\t"),
        convert_options=csv.ConvertOptions(
            column_types={"pmid": pa.int64(), "pub_year": pa.int16()}
        ),
    )
    db.register("paper_years", table)


def connect():
    return duckdb.connect(config={"threads": 3, "memory_limit": "6GiB", "temp_directory": ""})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("manifests", type=Path, nargs="+")
    parser.add_argument("--sql", help="Local DuckDB SQL. Without this, show table sizes.")
    parser.add_argument("--deep", action="store_true", help="Verify every Parquet SHA-256 first")
    args = parser.parse_args()
    with connect() as db:
        register(db, args.cache, args.manifests, deep=args.deep)
        if args.sql:
            db.sql(args.sql).show()
        else:
            for (name,) in db.sql("SHOW TABLES").fetchall():
                n = db.execute(f"SELECT count(*) FROM {name}").fetchall()[0][0]
                print(name, n)


if __name__ == "__main__":
    main()
