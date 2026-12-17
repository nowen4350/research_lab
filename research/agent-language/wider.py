"""Audit apparent first joint citations against all subject areas in native PubMed."""

import json
from pathlib import Path

# For the 2020 selection only. Candidate articles are dated 2011–2020.
SQL = """
WITH edges AS (
    SELECT pmid AS src, unnest(reference_pmids) AS target
    FROM articles WHERE year BETWEEN 2011 AND 2025
), mentions AS (
    SELECT src, list(DISTINCT target ORDER BY target) AS ids
    FROM edges SEMI JOIN (SELECT unnest(?) AS target) wanted USING (target)
    WHERE src <> target GROUP BY src
    HAVING count(DISTINCT target) >= 2
)
SELECT a.pmid, a.year, m.ids FROM articles a JOIN mentions m ON a.pmid=m.src
WHERE NOT coalesce(list_has_any(a.publication_types,?),false)
ORDER BY a.year, a.pmid
"""


def scan(database, ids, excluded):
    import duckdb

    if not ids or not all(type(i) is int and i > 0 for i in ids):
        raise ValueError("The wider scan requires positive integer PMIDs")
    config = {
        "enable_external_access": False,
        "threads": 2,
        "temp_directory": "",
        "memory_limit": "3GiB",
    }
    with duckdb.connect(str(database), read_only=True, config=config) as db:
        db.execute("SET enable_progress_bar = false")
        key = db.execute("SELECT id FROM snapshot").fetchone()[0]
        years = db.execute(
            """
            SELECT pmid,year FROM articles
            SEMI JOIN (SELECT unnest(?) AS pmid) wanted USING(pmid) ORDER BY pmid
        """,
            [ids],
        ).fetchall()
        if [i for i, _ in years] != sorted(ids) or not all(2011 <= y <= 2020 for _, y in years):
            raise ValueError("Missing endpoints or dates outside the 2020 comparison")
        citing = db.execute(SQL, [ids, excluded]).fetchall()
    if not citing:
        raise ValueError("No citation links recovered by the wider scan")
    return {"snapshot": key, "years": years, "records": citing}


def selected(folder):
    """Use the exact rankings and witnesses emitted by the benchmark."""
    from pair_study import SCREENS, digest
    from plan import compile_plan

    snapshot = json.loads((folder / "results.json").read_bytes())
    forecasts = json.loads((folder / "forecasts.json").read_bytes())
    later = json.loads((folder / "witnesses.json").read_bytes())
    if (
        digest(forecasts) != snapshot["forecasts_sha256"]
        or digest(later) != snapshot["witnesses_sha256"]
    ):
        raise ValueError("Rankings or witnesses do not match this run")
    rows = []
    for topic in SCREENS:
        group = topic + "-2020"
        for first, last in zip(forecasts[group]["lists"], later[group], strict=True):
            plan = compile_plan(last["program"])
            s = plan.search
            if (
                s != compile_plan(first["program"]).search
                or s.history.topic != topic
                or s.history.cutoff != 2020
                or plan.through != 2025
            ):
                raise ValueError("Expected the matching 2020 rankings and 2021–2025 check")
            name = s.ranking.name.lower() + ("_disjoint" if s.disjoint else "")
            for pair, witness in zip(first["pairs"], last["first"], strict=True):
                rows.append((topic, name, tuple(pair["pair"]), tuple(witness) if witness else None))
    return snapshot["snapshot"], rows


def audit(snapshot, rows, source):
    """Count earlier citations and inspect how far the observed overlap depends on scope."""
    from collections import Counter, defaultdict
    from itertools import combinations

    from pair_study import digest

    if source["snapshot"] != snapshot:
        raise ValueError("Cannot combine different PubMed snapshots")
    years = dict(source["years"])
    requested = {pair for _, _, pair, _ in rows}
    if not requested or set(years) != set().union(*requested):
        raise ValueError("Wider scan did not cover the selected IDs")
    witnesses = defaultdict(set)
    for pmid, y, refs in source["records"]:
        valid = sorted({p for p in refs if p != pmid and years[p] <= y})
        for pair in combinations(valid, 2):
            if pair in requested:
                witnesses[pair].add((y, pmid))
    by_method = defaultdict(Counter)
    details = []
    for topic, name, pair, observed in rows:
        matches = witnesses[pair]
        if observed and observed not in matches:
            raise ValueError("A topic witness is missing from the wider scan")
        prior = min((item for item in matches if item[0] <= 2020), default=None)
        later = min((item for item in matches if 2021 <= item[0] <= 2025), default=None)
        by_method[name].update(
            pairs=1,
            prior=int(bool(prior)),
            prior_and_topic_hit=int(bool(prior and observed)),
            later_without_prior=int(bool(later and not prior)),
        )
        details.append(
            {
                "screen": topic,
                "ranking": name,
                "pair": pair,
                "topic_later": observed,
                "wider_prior": prior,
                "wider_later": later,
            }
        )
    prior_pairs = {r["pair"] for r in details if r["wider_prior"]}
    later_pairs = {r["pair"] for r in details if r["wider_later"]}
    topic_hits = {r["pair"] for r in details if r["topic_later"]}
    summary = {
        "snapshot": snapshot,
        "details_sha256": digest(details),
        "distinct_pairs": len(requested),
        "with_prior": len(prior_pairs),
        "topic_hits": len(topic_hits),
        "topic_hits_with_prior": len(topic_hits & prior_pairs),
        "later_without_prior": len(later_pairs - prior_pairs),
        "later_outside_topic_only_without_prior": len(later_pairs - prior_pairs - topic_hits),
        "neither_period": len(requested - prior_pairs - later_pairs),
        "by_method": dict(by_method),
    }
    return summary, details


def main():
    import argparse

    from pair_study import HERE, STATUS, write

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("database", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    snapshot, rows = selected(args.folder)
    ids = sorted({p for _, _, pair, _ in rows for p in pair})
    summary, details = audit(snapshot, rows, scan(args.database, ids, sorted(STATUS)))
    write(args.folder / "scope-pairs.json", details)
    write(args.folder / "scope.json", summary)
    print(summary["with_prior"], "of", summary["distinct_pairs"], "had an earlier witness")
    if args.check and summary != json.loads((HERE / "scope.json").read_bytes()):
        raise ValueError("Wider counts changed. Inspect the output and snapshot.")


if __name__ == "__main__":
    main()
