"""Replay the retrospective owner, title and Defense study without a network connection."""

import argparse
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import duckdb
import mark_inputs as inputs
from mark_disclosures import aircraft, filing_checks, ownership
from mark_inputs import HERE
from mark_records import competition, evidence, review

from data import marts

STEPS = ("frame", "peers", "spend", "compare", "devices", "paths", "industry")
REFERENCE = HERE / "mark_results.json"


def metrics(db, script):
    """Every section must produce a nonempty table with an explicit name."""
    found = {}
    for part in script.split("-- @")[1:]:
        name, sql = part.strip().split("\n", 1)
        if not re.fullmatch("[a-z_]+", name) or name in found:
            raise ValueError(f"Invalid result name {name}")
        result = db.execute(sql)
        columns = [field[0] for field in result.description]
        rows = [dict(zip(columns, r, strict=True)) for r in result.fetchall()]
        if not rows or len(columns) != len(set(columns)):
            raise ValueError(f"Missing rows or ambiguous columns for {name}")
        found[name] = rows
    if not found:
        raise ValueError("No study queries")
    return found


def compare(actual, expected):
    if not actual or actual != expected:
        keys = set(actual) | set(expected)
        changed = [k for k in sorted(keys) if actual.get(k) != expected.get(k)]
        raise ValueError(f"Result mismatch in {changed}")


def network(root, study, cfg):
    """Re-use the earlier graph in a separate namespace with its original keys."""
    from data.collections import cache

    sub = inputs.source_lock("subawards")["sources"]["subawards"]["sha256"]
    years = json.loads((inputs.GRAPH / "years.json").read_bytes())["years"]
    if sub != years["2025"]["sha256"]:
        raise ValueError("The two FY2025 subaward sources diverged")
    with duckdb.connect(config=cfg) as db:
        marts.attach(db, study, "trace")
        for name, alias in [("gleif", "registry"), ("filers", "sec"), ("contracts", "procurement")]:
            cache.attach(db, root / "source-cache", inputs.source_lock(name), alias)
        db.execute("""
         CREATE TEMP VIEW raw AS SELECT buyer AS prime_awardee_uei,
          seller AS subawardee_uei,award AS prime_award_unique_key,
          country AS subawardee_country_code,
          parent_id AS subawardee_parent_uei,label AS subawardee_name,
          buyer_name AS prime_awardee_name
         FROM trace.sub WHERE fy=2025""")
        db.execute((HERE / "network.sql").read_text())
        result = metrics(db, (HERE / "mark_network.sql").read_text())
        if result["network_edges"] != json.loads((HERE / "network.json").read_bytes())["edges"]:
            raise ValueError("Prior graph counts changed")
        return result


def run(root, records, output):
    # Never materialize private data in Git or over an older replay.
    if not output.resolve().is_relative_to(
        (HERE.parents[1] / ".local/mark-influence/v1").resolve()
    ):
        raise ValueError("Choose a new directory under .local/mark-influence/v1")
    output.mkdir(parents=True, exist_ok=False)
    start = monotonic()

    def progress(name):
        print(f"{monotonic() - start:7.1f}s  {name}", flush=True)

    with TemporaryDirectory(dir=output) as tmp:
        cfg = {
            "threads": 4,
            "memory_limit": "12GB",
            "preserve_insertion_order": False,
            "temp_directory": tmp,
        }
        with duckdb.connect(str(output / "study.duckdb"), config=cfg) as db:
            progress("Reading verified archives")
            inputs.spending(db, root, Path(tmp))
            inputs.collections(db, root, Path(tmp))
            for name in STEPS:
                progress(name)
                db.execute((HERE / f"mark_{name}.sql").read_text())
            progress("Checking the corporate records and review coverage")
            results = review(db, records)
            results["sunward"] = aircraft(db, records)
            progress("Aggregating")
            results.update(metrics(db, (HERE / "mark_metrics.sql").read_text()))
            db.execute("CHECKPOINT")
        progress("Checking the prior network")
        results.update(network(root, output / "study.duckdb", cfg))
    data = json.dumps(results, ensure_ascii=False, indent=2, default=str) + "\n"
    (output / "results.json").write_text(data)
    compare(json.loads(data), json.loads(REFERENCE.read_bytes()))
    progress(f"Finished {len(results)} tables, {sum(map(len, results.values()))} rows")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("evidence", type=Path, help="Private pinned documents directory")
    ap.add_argument("--root", type=Path, help="Read-only lab inputs, including source-cache/")
    ap.add_argument("--build", type=Path, help="New private output folder")
    ap.add_argument("--check", type=Path, help="Compare an earlier results.json without rebuilding")
    args = ap.parse_args()
    if bool(args.build) != bool(args.root) or (args.build and args.check):
        ap.error("Pair --build with --root or pass --check alone")
    os.umask(0o077)
    records = evidence(args.evidence)
    print(f"Verified {len(records)} evidence objects", flush=True)
    if not args.build and not args.check:
        # Check issuer passages and order terms even without the large collection caches.
        issuers = ownership(records)
        filing_checks(records)
        orders = competition(records)
        reference = json.loads(REFERENCE.read_bytes())
        compare({"competition": orders}, {"competition": reference["competition"]})
        print(f"Checked {len(issuers)} issuer rows and {len(orders)} order–contract pairs")
    if args.check:
        actual = json.loads(args.check.read_bytes())
        compare(actual, json.loads(REFERENCE.read_bytes()))
        print(f"Matched {len(actual)} result tables")
    if args.build:
        run(args.root, records, args.build)


if __name__ == "__main__":
    main()
