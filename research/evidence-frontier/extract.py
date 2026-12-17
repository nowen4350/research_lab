"""Send a private, compressed title screen from a read-only native database to stdout."""

import argparse
import gzip
import json
import sys
from pathlib import Path

import duckdb


def extract(database, sql, output, ids=None):
    with duckdb.connect(
        str(database),
        read_only=True,
        config={
            "enable_external_access": False,
            "threads": 3,
            "memory_limit": "5GiB",
            "temp_directory": "",
            "max_temp_directory_size": "60GB",
        },
    ) as db:
        db.execute("SET enable_progress_bar = false")
        key = db.execute("select id from snapshot").fetchone()[0]
        counts = db.execute("""
            SELECT year, count(*), count(title) FROM articles
            WHERE year BETWEEN 1980 AND 2026 GROUP BY year ORDER BY year
        """).fetchall()
        header = {"snapshot": key, "years": counts, "duckdb": duckdb.__version__}
        print(key, len(counts), "publication years", file=sys.stderr, flush=True)
        result = db.execute(sql, [ids] if ids is not None else [])
        count = 0
        with gzip.GzipFile(fileobj=output, mode="wb", compresslevel=2, mtime=0) as stream:
            stream.write((json.dumps(header) + "\n").encode())
            while batch := result.fetchmany(2048):
                for record in batch:
                    stream.write((json.dumps(record, ensure_ascii=False) + "\n").encode())
                count += len(batch)
            if count == 0:
                raise ValueError("Empty title screen")
        print(count, "unique records exported", file=sys.stderr, flush=True)


def by_id(database, ids, output):
    if not ids or not all(type(i) is int and i > 0 for i in ids):
        raise ValueError("Need positive PMIDs")
    extract(
        database,
        """
        SELECT pmid, year, false, false, false, false, title, abstract, doi,
               publication_types, reference_pmids
        FROM articles SEMI JOIN (SELECT unnest(?) AS pmid) requested USING(pmid)
        WHERE year BETWEEN 1980 AND 2026
    """,
        output,
        ids,
    )


def by_pmc(database, ids, output):
    if not ids or not all(type(i) is int and i > 0 for i in ids):
        raise ValueError("Need numeric parts of PMC identifiers")
    extract(
        database,
        """
        SELECT pmc, pmid, abstract
        FROM articles SEMI JOIN (SELECT 'PMC' || unnest(?) AS pmc) wanted USING(pmc)
        WHERE abstract IS NOT NULL
        ORDER BY pmc,pmid
    """,
        output,
        ids,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    selector = parser.add_mutually_exclusive_group()
    selector.add_argument("--ids", type=Path)
    selector.add_argument("--pmc", type=Path)
    args = parser.parse_args()
    if args.pmc:
        by_pmc(args.database, json.loads(args.pmc.read_bytes()), sys.stdout.buffer)
    elif args.ids:
        by_id(args.database, json.loads(args.ids.read_bytes()), sys.stdout.buffer)
    else:
        extract(
            args.database, Path(__file__).with_name("cohort.sql").read_text(), sys.stdout.buffer
        )
