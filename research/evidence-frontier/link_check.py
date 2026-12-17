"""Cross-check registry references against trial IDs in all local PubMed titles and abstracts."""

import argparse
import json
import sys
from pathlib import Path

import duckdb


def scan(database, sql, ids):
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
        key = db.execute("SELECT id FROM snapshot").fetchone()[0]
        hits = db.execute(sql, [sorted(set(ids))]).fetchall()
    if not hits:
        raise ValueError("No registry numbers matched. Check the snapshot.")
    json.dump({"snapshot": key, "links": hits}, sys.stdout)
    print(len(hits), "NCT-PMID pairs", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("registry", type=Path)
    args = parser.parse_args()
    groups = json.loads(args.registry.read_bytes())["studies"]
    scan(
        args.database,
        Path(__file__).with_name("registry_links.sql").read_text(),
        set().union(*groups.values()),
    )
