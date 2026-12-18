"""Trace a PMID to possible NIH funding and optionally add reviewed cross-agency evidence."""

import argparse
import json
from pathlib import Path

from grant_study import HERE, LAB, catalog, money_string, row

from research.micromachines.awards import check

EXAMPLE = LAB / "research/micromachines/awards.json"


def trace(db, pmid, reviewed=None):
    if pmid <= 0:
        raise ValueError("A positive PMID is required")
    db.execute("SET VARIABLE pmid = ?", [pmid])
    db.execute(
        "CREATE TEMP TABLE reviewed(fain VARCHAR PRIMARY KEY, expected VARCHAR, evidence VARCHAR)"
    )
    if reviewed is not None:
        check(reviewed)
        if str(pmid) != reviewed["pmid"]:
            raise ValueError("Reviewed awards belong to a different PMID")
        for item in reviewed["links"]:
            db.execute(
                "INSERT INTO reviewed VALUES (?, ?, ?)",
                [item["fain"], item["award"], ", ".join(sorted(set(item["evidence"])))],
            )
    db.execute((HERE / "trail.sql").read_text())
    stats = row(
        db,
        """
        SELECT count(*) AS actions, count(DISTINCT transaction_id) AS ids,
               count(*) FILTER (obligation IS NULL OR award_id IS NULL) AS incomplete
        FROM hits
    """,
    )
    if stats["ids"] != stats["actions"] or stats["incomplete"]:
        raise ValueError("Repeated or incomplete actions. Check the source.")
    result = db.execute("SELECT * FROM trace ORDER BY fain, award_id")
    names = [c[0] for c in result.description]
    return [dict(zip(names, r, strict=True)) for r in result.fetchall()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("pmid", type=int)
    parser.add_argument(
        "--reviewed", type=Path, help="Reviewed awards in the ModMag example format"
    )
    parser.add_argument("--check", action="store_true", help="Verify the published example")
    args = parser.parse_args()
    if args.check and args.reviewed:
        parser.error("--check uses only the published example")
    path = EXAMPLE if args.check else args.reviewed
    reviewed = json.loads(path.read_bytes()) if path else None
    manifests = [
        LAB / "data/funding" / name for name in ("assistance-v1.json", "nih-links-v1.json")
    ]
    with catalog.connect() as db:
        catalog.register(db, args.root / "cache", manifests, deep=args.check)
        results = trace(db, args.pmid, reviewed)
    if args.check:
        expected = {entry["award"] for entry in reviewed["links"]}
        found = {r["award_id"] for r in results if r["expected"] and r["matches"] == 1}
        indexed = {r["fain"] for r in results if r["in_link_files"]}
        if expected != found or indexed != {"R35GM147451"}:
            raise ValueError("Example coverage changed")
        print("Verified", len(found), "reviewed awards,", len(indexed), "annual-file match")
    else:
        print(
            json.dumps({"pmid": args.pmid, "candidates": results}, indent=2, default=money_string)
        )


if __name__ == "__main__":
    main()
