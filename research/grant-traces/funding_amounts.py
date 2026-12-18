"""Reconcile counts, retain nonzero differences and test adjacent reporting years."""

import argparse
import json
from pathlib import Path

from grant_study import HERE, LAB, attach_years, bind, catalog, extract, money_string, row, save

from data.funding import sources


def nearby(lock, year):
    """Only use complete, non-overlapping Treasury years on either side."""
    sources.validate(lock)
    required = {(year - 1, "All"), (year + 1, "All")}
    selected = {k: v for k, v in lock["sources"].items() if sources.identify(k) in required}
    if len(selected) != 2:
        raise ValueError("Need complete Treasury files on both sides")
    return {"format": 1, "sources": selected}


def summarize(db, reference):
    db.execute((HERE / "differences.sql").read_text())
    totals = row(
        db,
        """
        SELECT count(*) AS projects,
               count(*) FILTER (n != ids OR n != costs OR n != known_types OR n != applications
                                OR delta IS NULL) AS invalid,
               count(*) FILTER (delta != 0) AS gaps,
               count(*) FILTER (delta > 0) AS higher,
               count(*) FILTER (delta < 0) AS lower,
               count(*) FILTER (total_cost = net AND delta != 0) AS new_differences,
               sum(delta) AS signed, sum(abs(delta)) AS absolute,
               median(abs(delta)) FILTER (delta != 0) AS median_absolute,
               max(abs(delta)) AS largest_absolute
        FROM compared
    """,
    )
    flags = row(
        db,
        """
        SELECT count(*) FILTER (recipients > 1) AS several_recipients,
               count(*) FILTER (missing_recipient > 0) AS missing_recipient,
               count(*) FILTER (previous) AS previous_year,
               count(*) FILTER (following) AS following_year,
               count(*) FILTER (other_id) AS other_award_id,
               count(*) FILTER (one_offset) AS single_action_offset,
               count(*) FILTER (same_recipient_offset) AS same_recipient_offset,
               count(*) FILTER (year_offset) AS adjacent_total_offset,
               count(*) FILTER (year_offset AND one_offset) AS both_offsets,
               sum(abs(delta)) FILTER (NOT (year_offset OR one_offset)) AS no_offset_absolute,
               count(*) FILTER (transfer AND total_cost = net) AS new_transfer_differences,
               sum(abs(delta)) FILTER (transfer AND total_cost = net) AS new_transfer_absolute
        FROM differences
    """,
    )
    by_type = db.execute("""
        SELECT types, count(*), count(*) FILTER (delta > 0), count(*) FILTER (delta < 0),
               sum(delta), sum(abs(delta))
        FROM compared GROUP BY types ORDER BY types
    """).fetchall()
    by_code = db.execute("""
        SELECT codes, count(*), count(*) FILTER (delta > 0), count(*) FILTER (delta < 0),
               sum(delta), sum(abs(delta))
        FROM differences GROUP BY codes ORDER BY codes
    """).fetchall()
    for rows, denominator in (
        (by_type, totals["projects"]),
        (by_code, totals["gaps"]),
    ):
        if not rows or [sum(col) for col in list(zip(*rows, strict=True))[1:]] != [
            denominator,
            totals["higher"],
            totals["lower"],
            totals["signed"],
            totals["absolute"],
        ]:
            raise ValueError("Disjoint totals differ")
    money = reference["money"]
    if (
        totals["invalid"]
        or totals["projects"] != reference["coverage"]["nih"]
        or totals["gaps"] != money["differing_annual_cost"]
        or totals["new_differences"] != money["new_differences"]
    ):
        raise ValueError("Incomplete applications or unexpected cohort")
    return {
        "totals": totals,
        "flags_among_gaps": flags,
        "columns": ["codes", "count", "higher", "lower", "signed", "absolute"],
        "application_types_all": by_type,
        "action_types_among_gaps": by_code,
    }


def audit_year(root, year, treasury):
    reference = json.loads((HERE / f"fy{year}-v1.json").read_bytes())
    # The follow-up explicitly uses the revised grant definition for all three years.
    reference = dict(reference, projection=extract.recipe())
    subset = nearby(treasury, year)
    with catalog.connect() as db:
        inputs, data = bind(db, root, year, reference=reference)
        attach_years(db, data)
        db.execute((HERE / "outcomes.sql").read_text())
        files = extract.paths(subset, root / "cache", deep=True)["actions"]
        db.read_parquet(files, hive_partitioning=False).create_view("adjacent")
        result = summarize(db, reference)
    return {**inputs, "adjacent_sha256": sources.identity(subset), **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--record", type=Path)
    args = parser.parse_args()
    treasury = json.loads((LAB / "data/funding/assistance-v1.json").read_bytes())
    results = [audit_year(args.root, year, treasury) for year in (2016, 2019)]
    data = (json.dumps(results, indent=2, default=money_string) + "\n").encode()
    if args.check and json.loads(data) != json.loads((HERE / "differences-v1.json").read_bytes()):
        raise ValueError("Changed funding differences")
    if args.record:
        save(args.record, data)
    for study in results:
        s = study["totals"]
        print(study["fy"], s["gaps"], "differences among", s["projects"], "projects")


if __name__ == "__main__":
    main()
