"""Replay the small aggregate tables from two local, read-only PubMed databases."""

import argparse
import json
import sys
from pathlib import Path

from warehouse import intervals, literature, native

LAB = Path(__file__).resolve().parents[2]
CCA = "cholangiocarcinoma"
CHECKS = "statistical-checks"
QUERIES = {
    CCA: ("timeline", "cca_methods", "method_counts", "scope_sensitivity", "reported_percentages"),
    CHECKS: ("interval_counts", "flags_by_citations", "flags_standardized"),
}


def queries():
    return {
        name: {table: (LAB / "research" / name / f"{table}.sql").read_text() for table in tables}
        for name, tables in QUERIES.items()
    }


def check_parser(db):
    """Compare multiplicities too. The three screens never use the optional Wald estimate."""
    result = db.sql(f"""
        WITH fresh AS MATERIALIZED ({intervals.extract()}),
        saved AS MATERIALIZED (SELECT * EXCLUDE(approx_wald_p) FROM reported_intervals)
        SELECT (SELECT count(*) FROM fresh),
               (SELECT count(*) FROM (SELECT * FROM fresh EXCEPT ALL SELECT * FROM saved)),
               (SELECT count(*) FROM (SELECT * FROM saved EXCEPT ALL SELECT * FROM fresh))
    """).fetchall()
    [(count, missing, extra)] = result
    if not count or missing or extra:
        raise ValueError(f"Parsed {count} pairs, {missing} missing and {extra} extra in cache")
    return count


def screen_digest(db):
    # A storage binding can change a cache key. Compare the actual input to
    # the three analyses instead, including papers with no parsed pairs.
    [(digest,)] = db.sql("""
        WITH inputs AS (
            SELECT pmid, year, citing_pmids, count(i.pmid) AS pairs, count(p_value) AS paired,
                   countif(signal='check p-value') AS p_flag,
                   countif(signal='limits reversed') AS reversed,
                   countif(signal='outside interval') AS outside
            FROM studies LEFT JOIN reported_intervals i USING(pmid)
            GROUP BY pmid, year, citing_pmids
        )
        SELECT sha256(string_agg(concat_ws('/',pmid,year,citing_pmids,pairs,paired,
                                             p_flag,reversed,outside), ',' ORDER BY pmid))
        FROM inputs
    """).fetchall()
    if not digest:
        raise ValueError("No screened studies")
    return digest


def open_input(root, name, marts):
    if marts:
        from data.marts import open_mart

        return open_mart("biliary-v1" if name == CCA else "stats-v1", root, deep=True)
    return native.open_local(root, literature.TOPIC if name == CCA else "full")


def collect(root, scripts, *, reparse=False, marts=False):
    """Run only the named aggregate queries. Never read a collection from the network."""
    if marts and reparse:
        raise ValueError("Reparsing intervals requires the full study texts")
    results = {}
    for name, tables in QUERIES.items():
        with open_input(root, name, marts) as db:
            metadata = (
                "SELECT id, recipe_sha256 FROM snapshot"
                if name == CCA
                else """SELECT id, recipe FROM snapshot JOIN interval_cache ON id = snapshot_id
                   WHERE pairs = (SELECT count(*) FROM reported_intervals)"""
            )
            rows = db.sql(metadata).fetchall()
            if len(rows) != 1 or not all(rows[0]):
                raise ValueError(f"Missing or inconsistent snapshot for {name}")
            key, recipe = rows[0]
            output = {"snapshot": key}
            if name == CCA:
                output["topic_recipe_sha256"] = recipe
            else:
                output["screen_input_sha256"] = screen_digest(db)
                if reparse:
                    check_parser(db)
            for table in tables:
                result = db.sql(scripts[name][table])
                records = result.limit(101).fetchall()
                if not 1 <= len(records) <= 100:
                    raise ValueError(f"Unexpected row count for {table}")
                output[table] = [dict(zip(result.columns, r, strict=True)) for r in records]
            results[name] = output
    if results[CCA]["snapshot"] != results[CHECKS]["snapshot"]:
        raise ValueError("Topic and screen must come from the same PubMed snapshot")
    return results


def reference():
    return {
        name: json.loads((LAB / "research" / name / "results.json").read_bytes())
        for name in QUERIES
    }


def verify(actual):
    expected = reference()
    if actual != expected:
        changed = [
            f"{study}/{key}"
            for study, data in expected.items()
            for key in data
            if data[key] != actual.get(study, {}).get(key)
        ]
        raise ValueError(f"Snapshot, recipe or results changed. Review {changed}")
    tables = [actual[name][key] for name, keys in QUERIES.items() for key in keys]
    if not all(tables):
        raise ValueError("Empty result table")
    count = sum(map(len, tables))
    return f"Verified {len(tables)} tables and {count} rows on {actual[CCA]['snapshot']}"


if __name__ == "__main__":
    sys.path.insert(0, str(LAB))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root", type=Path, help="Warehouse root containing native/ or mart objects/"
    )
    parser.add_argument("--marts", action="store_true", help="Use stats-v1 and biliary-v1")
    parser.add_argument("--check", action="store_true", help="Compare with the two reference runs")
    parser.add_argument("--reparse", action="store_true", help="Also re-extract every interval")
    options = parser.parse_args()
    data = collect(options.root, queries(), reparse=options.reparse, marts=options.marts)
    print(verify(data) if options.check else json.dumps(data, indent=2, allow_nan=False))
