"""Replay the fixed-year funding cohort with its small private PubMed year lookup."""

import argparse
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as csv

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from data.funding import catalog, extract
from research.archive_pin import digest, save

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]


def row(db, sql):
    result = db.execute(sql)
    return dict(zip((c[0] for c in result.description), result.fetchall()[0], strict=True))


def cohort(db, year):
    db.execute("SET VARIABLE fy = ?", [year])
    db.execute("SET VARIABLE through_year = 2025")
    db.execute((HERE / "cohort.sql").read_text())
    checks = row(
        db,
        """
        SELECT (SELECT count(*) FROM candidates) AS candidates,
               (SELECT count(DISTINCT project) FROM candidates) AS cores,
               (SELECT count(*) FROM matched) AS matches,
               (SELECT count(*) FROM cohort) AS selected,
               (SELECT count(DISTINCT award_id) FROM cohort) AS awards,
               (SELECT count(DISTINCT transaction_id) FROM matched_actions) AS ids,
               (SELECT count(*) FROM matched_actions) AS transactions,
               (SELECT count(*) FROM matched_actions
                  WHERE award_id IS NULL OR subagency IS NULL OR obligation IS NULL) AS invalid,
               (SELECT count(*) FROM pairs) AS pairs
    """,
    )
    if (
        checks["candidates"] != checks["cores"]
        or checks["matches"] != checks["cores"]
        or checks["selected"] != checks["awards"]
        or checks["ids"] != checks["transactions"]
        or checks["invalid"]
        or not checks["selected"]
        or not checks["pairs"]
    ):
        raise ValueError(f"Empty or ambiguous grant cohort {checks}")


def lookup(db, pubmed):
    path = str(pubmed.resolve(strict=True)).replace("'", "''")
    db.execute(f"ATTACH '{path}' AS pubmed (READ_ONLY)")
    try:
        [(snapshot,)] = db.sql("SELECT id FROM pubmed.snapshot").fetchall()
        records = db.sql("""
            SELECT pmid, year FROM pubmed.articles SEMI JOIN pairs USING (pmid) ORDER BY pmid
        """).fetchall()
        return snapshot, "".join(f"{p}\t{y or ''}\n" for p, y in records).encode()
    finally:
        db.execute("DETACH pubmed")


def attach_years(db, data):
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
    present, known, unique = db.execute("""
        SELECT count(*), count(pub_year), count(DISTINCT pmid) FROM paper_years
    """).fetchall()[0]
    if not known or present != unique:
        raise ValueError("Missing years or duplicate PubMed identifiers")
    if db.execute("SELECT count(*) FROM paper_years ANTI JOIN pairs USING (pmid)").fetchall()[0][0]:
        raise ValueError("Unrelated papers in the year lookup")


def measure(db, data):
    attach_years(db, data)
    db.execute((HERE / "outcomes.sql").read_text())
    coverage = row(
        db,
        """
        SELECT count(*) AS new_projects,
               count(*) FILTER (subagency = '7529') AS nih,
               count(*) FILTER (subagency != '7529') AS other_hhs,
               count(*) FILTER (award_id IS NULL) AS unmatched
        FROM matched
    """,
    )
    money = row(
        db,
        """
        SELECT sum(actions) AS transactions, sum(reversals) AS negative_actions,
               count(*) FILTER (net=0) AS zero_net, sum(net) AS signed_obligations,
               sum(total_cost) AS new_application_cost, sum(annual_cost) AS parent_year_cost,
               count(*) FILTER (total_cost != net) AS differing_new_cost,
               count(*) FILTER (annual_cost != net) AS differing_annual_cost,
               count(*) FILTER (total_cost != net AND annual_cost = net) AS reconciled,
               count(*) FILTER (total_cost = net AND annual_cost != net) AS new_differences,
               count(*) FILTER (supplements > 0) AS with_supplements
        FROM amounts
    """,
    )
    papers = row(
        db,
        """
        SELECT (SELECT count(*) FROM links SEMI JOIN cohort USING (project)) AS raw_links,
               (SELECT count(*) FROM cohort ANTI JOIN pairs USING (project)) AS no_links_any_file,
               count(*) AS pairs, count(DISTINCT o.pmid) AS unique_papers,
               count(DISTINCT o.pmid) FILTER (y.pmid IS NULL) AS missing_pmid,
               count(DISTINCT o.pmid) FILTER (lag_years IS NULL) AS undated,
               count(DISTINCT project) FILTER (lag_years IS NULL) AS projects_with_undated,
               count(DISTINCT project) FILTER (lag_years < 0) AS projects_with_prior,
               count(DISTINCT project) FILTER (lag_years = 0) AS projects_with_same_year
        FROM observed o LEFT JOIN paper_years y USING (pmid)
    """,
    )
    timing = row(
        db,
        """
        SELECT count(*) FILTER (no2 AND yes5) AS delayed,
               count(*) FILTER (no2 AND yes5 AND undated > 0) AS delayed_with_unknown,
               count(*) FILTER (no2 AND NOT yes5 AND undated > 0) AS still_missing_with_unknown,
               count(*) FILTER (no2 AND same_year = 0) AS no2_including_award_year,
               count(*) FILTER (NOT yes5 AND same_year = 0) AS no5_including_award_year,
               count(*) FILTER (no2 AND same_year = 0 AND yes5) AS delayed_including_award_year
        FROM (
            SELECT coalesce(first_lag > 2, true) AS no2,
                   coalesce(first_lag <= 5, false) AS yes5, *
            FROM first_seen
        )
    """,
    )
    results = db.execute("SELECT * FROM totals ORDER BY h")
    cols = [c[0] for c in results.description]
    windows = [dict(zip(cols, r, strict=True)) for r in results.fetchall()]
    if (
        len(windows) < 2
        or not windows[1]["papers"]
        or any(
            w["projects"] != coverage["nih"]
            or w["linked"] + w["no_link"] != w["projects"]
            or w["net_all"] != money["signed_obligations"]
            or w["papers"] > w["pairs"]
            for w in windows
        )
        or timing["delayed"] != windows[0]["no_link"] - windows[1]["no_link"]
        or timing["no2_including_award_year"]
        != windows[0]["no_link"] - windows[0]["same_year_only"]
        or timing["no5_including_award_year"]
        != windows[1]["no_link"] - windows[1]["same_year_only"]
        or timing["delayed_including_award_year"]
        != timing["no2_including_award_year"] - timing["no5_including_award_year"]
        or timing["delayed_with_unknown"] + timing["still_missing_with_unknown"]
        != windows[0]["unresolved"]
    ):
        raise ValueError("Incomplete horizon or inconsistent project totals")
    return dict(coverage=coverage, money=money, papers=papers, timing=timing, windows=windows)


def year_path(root, inputs):
    return root / "years" / f"funding-years-{inputs['years_sha256']}.tsv"


def bind(db, root, year, *, pubmed=None, reference=None):
    """Verify the files and cohort before any outcome measurement."""
    manifests = [
        LAB / "data/funding" / f"{part}-v1.json"
        for part in (f"assistance-fy{year}", f"nih-projects-fy{year}", "nih-links")
    ]
    projection = reference["projection"] if reference is not None else extract.recipe()
    identities = catalog.register(db, root / "cache", manifests, projection=projection)
    cohort(db, year)
    if pubmed:
        snapshot, data = lookup(db, pubmed)
    elif reference:
        snapshot = reference["pubmed"]
        data = year_path(root, reference).read_bytes()
    else:
        raise ValueError("Supply a year lookup reference or the original PubMed file")
    inputs = {
        "fy": year,
        "releases": identities,
        "projection": projection,
        "pubmed": snapshot,
        "years_sha256": digest(data),
    }
    if reference is not None and any(reference.get(k) != v for k, v in inputs.items()):
        raise ValueError("Changed funding release, reader or year lookup")
    return inputs, data


def analyze(root, year, *, pubmed=None, reference=None):
    with catalog.connect() as db:
        inputs, data = bind(db, root, year, pubmed=pubmed, reference=reference)
        result = {**inputs, **measure(db, data)}
    result = json.loads(json.dumps(result, default=money_string))
    if reference is not None and result != reference:
        changed = sorted(k for k in result.keys() | reference if result.get(k) != reference.get(k))
        raise ValueError(f"Changed funding inputs or results {changed}")
    if pubmed:
        target = year_path(root, inputs)
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(target, data)
    return result


def money_string(value):
    if not isinstance(value, Decimal):
        raise TypeError(type(value))
    return str(value)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--year", type=int, default=2016)
    parser.add_argument("--pubmed", type=Path, help="Regenerate years from the native file")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--record", type=Path, help="Create a new aggregate file")
    args = parser.parse_args()
    if args.record and not args.pubmed:
        parser.error("--record needs --pubmed")
    reference = None
    if args.check:
        reference = json.loads((HERE / f"fy{args.year}-v1.json").read_bytes())
    result = analyze(args.root, args.year, pubmed=args.pubmed, reference=reference)
    if args.record:
        save(args.record, (json.dumps(result, indent=2) + "\n").encode())
    print(args.year, result["coverage"], "Five years", result["windows"][1])


if __name__ == "__main__":
    main()
