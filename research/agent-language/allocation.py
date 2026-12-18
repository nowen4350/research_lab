"""Replay a reading budget on previously unqueried records from the 2015 selection."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from direct import collect
from pair_study import HERE, SCREENS, digest, read_records, write
from wider import selected


def prepare(folder, cache):
    """Form the questions and the order of checks without access to Crossref answers."""
    snapshot, rows = selected(folder)
    key, records = read_records(cache, 2020)
    if key != snapshot:
        raise ValueError("Different PubMed snapshots")
    old = {i for _, _, pair, _ in rows for i in pair}
    forecasts = json.loads((folder / "forecasts.json").read_bytes())
    pairs = {
        tuple(row["pair"])
        for topic in SCREENS
        for ranking in forecasts[topic + "-2015"]["lists"]
        for row in ranking["pairs"]
    }
    remaining = {p for p in pairs if old.isdisjoint(p)}
    eligible = {p for p in remaining if all(records[i].doi for i in p)}
    dois = {i: records[i].doi.strip().lower() for p in eligible for i in p}
    previous = {records[i].doi.strip().lower() for i in old if records[i].doi}
    if not dois or len(set(dois.values())) != len(dois) or previous.intersection(dois.values()):
        raise ValueError("Expected distinct DOIs outside the 2020 audit")
    targets = defaultdict(set)
    missing = set()
    for a, b in eligible:
        for i, j in ((a, b), (b, a)):
            if records[i].year >= records[j].year:
                targets[dois[i]].add(dois[j])
                if not records[i].refs:
                    missing.add(dois[i])

    def order(doi):
        return -len(targets[doi]), hashlib.sha256(doi.encode()).hexdigest()

    most = sorted(targets, key=order)
    return {
        "snapshot": key,
        "pairs": len(pairs),
        "disjoint_from_2020": len(remaining),
        "both_dois": len(eligible),
        "directions": sum(map(len, targets.values())),
        "possible_sources": len(targets),
        "missing_lists": len(missing),
        "targets": {doi: sorted(refs) for doi, refs in targets.items()},
        "orders": {
            "missing_first": sorted(most, key=lambda doi: doi not in missing),
            "most_targets": most,
        },
    }


def score(plan, response, budgets=(20, 50, 100)):
    targets = plan["targets"]
    all_targets = sorted({j for js in targets.values() for j in js})
    if response["requested"] != sorted(targets) or response["targets"] != all_targets:
        raise ValueError("The Crossref data belong to a different list of questions")
    answers = response["matched"]
    if not answers or answers.keys() - targets.keys():
        raise ValueError("Expected answers to the requested questions")
    hits = {
        i: len(set(js).intersection(answers.get(i, {}).get("links", [])))
        for i, js in targets.items()
    }
    count = len(hits)
    missing = plan["orders"]["missing_first"][: plan["missing_lists"]]
    table = {}
    for budget in (*budgets, count):
        if not 1 <= budget <= count:
            raise ValueError("The reading budget exceeds the available records")
        outcomes = {
            name: sum(hits[i] for i in order[:budget]) for name, order in plan["orders"].items()
        }
        outcomes["uniform_expected"] = round(budget * sum(hits.values()) / count, 3)
        table[str(budget)] = outcomes
    return {
        **{k: v for k, v in plan.items() if k not in ("targets", "orders")},
        "search_sha256": digest(plan),
        "crossref_date": response["retrieved"],
        "crossref_sha256": digest(response),
        "returned": len(answers),
        "with_doi_references": sum(r["has_doi_refs"] for r in answers.values()),
        "sources_with_matches": sum(bool(n) for n in hits.values()),
        "matches_from_empty_lists": sum(hits[i] for i in missing),
        "matches_by_budget": table,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true", help="query the remaining public DOIs")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--brief", action="store_true", help="show source counts only")
    args = parser.parse_args()
    plan = prepare(args.folder, args.cache)
    target = args.folder / "crossref-2015.json"
    questions = args.folder / "questions-2015.json"
    if args.fetch and not questions.exists():
        write(questions, plan)
    if json.loads(questions.read_bytes()) != plan:
        raise ValueError("The saved questions or rankings changed")
    if args.fetch:
        if target.exists():
            raise FileExistsError(f"Use the existing {target} without --fetch")
        fetch_into(args.folder, plan, target)
    result = score(plan, json.loads(target.read_bytes()))
    if args.check and result != json.loads((HERE / "allocation.json").read_bytes()):
        raise ValueError("The allocation result differs from the saved run")
    if args.brief:
        print(f"Received {result['returned']} of {result['possible_sources']} source records.")
    else:
        print(json.dumps(result, indent=2))


def fetch_into(folder, plan, target):
    targets = plan["targets"]
    answers = collect(
        targets,
        checkpoints=folder / "crossref-batches",
        targets={j for js in targets.values() for j in js},
    )
    write(target, answers)


if __name__ == "__main__":
    main()
