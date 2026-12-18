"""Compare an abstract search with a route starting from randomized registrations."""

import argparse
import json
import re
import sys
from pathlib import Path

import policy_search
import screen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evidence-frontier"))
try:
    import corpus
    from registry import FILTER, SEARCHES
finally:
    sys.path.pop(0)

MARKER = re.compile(
    r"\b(?:ctDNA|circulating[ -]tumou?r[ -]DNA|m(?:inimal|olecular)[ -]residual[ -]disease|MRD)\b",
    re.I,
)


def directions(broad, mentions):
    """Keep an ID in the abstract and a registry reference as separate observations."""
    source = set()
    for trial, study in broad.items():
        p = study["protocolSection"]
        if (
            p["identificationModule"]["nctId"] != trial
            or p["designModule"]["designInfo"]["allocation"] != "RANDOMIZED"
        ):
            raise ValueError("Unrecognized randomized study")
        source.update((trial, i) for i, _ in corpus.registry_links(study))
    printed = {(n, i) for n, i in mentions if n in broad}
    if not source or not printed:
        raise ValueError("Missing trial links")
    return source, printed


def trace(broad, narrow, mentions, papers, reports):
    source, printed = directions(broad, mentions)
    pairs = source | printed
    ids = {i for n, i in pairs}
    if ids != papers.keys():
        raise ValueError("Missing trial links or local records")
    if printed != {(n, i) for i in ids for n in papers[i].registrations if n in broad}:
        raise ValueError("Extracted trial identifiers disagree")
    matching = {i for i in ids if MARKER.search(papers[i].text)}
    if not matching:
        raise ValueError("No marker matches. Check the extract.")
    for i in ids & reports.keys():
        p, row = papers[i], reports[i]
        if (p.title, p.abstract) != (row["title"], row["abstract"]):
            raise ValueError("Two PubMed extracts disagree")
    mutual = {(n, i) for n, i in printed & source if i in matching}
    return {
        "broad_randomized": len(broad),
        "also_in_marker_search": len(broad.keys() & narrow.keys()),
        "registrations_in_pairs": len({n for n, i in pairs}),
        "registry_pairs": len(source),
        "printed_pairs": len(printed),
        "both": len(printed & source),
        "pairs": len(pairs),
        "reports": len(ids),
        "with_abstract": sum(bool(papers[i].abstract) for i in ids),
        "marker_mentions": len(matching),
        "also_in_paper_search": len(matching & reports.keys()),
        "marker_reports_with_both_links": len({i for n, i in mutual}),
        "of_these_in_marker_registry": len({i for n, i in mutual if n in narrow}),
        "link_input_sha256": policy_search.digest(
            {
                "registry": sorted(source),
                "text": sorted(printed),
                "screen": [(i, papers[i].title, papers[i].abstract) for i in sorted(ids)],
            }
        ),
    }


def registry_files(evidence):
    broad = json.loads((evidence / "registry/snapshot.json").read_bytes())
    mentions = json.loads((evidence / "registry/mentions.json").read_bytes())
    if broad["filter"] != FILTER or broad["rules"]["biliary"] != SEARCHES["biliary"]:
        raise ValueError("Wrong randomized registry screen")
    return broad, mentions


def collect(run, evidence):
    data = json.loads((run / "policy/policy-input.json").read_bytes())
    search = policy_search.summarize(data)
    if search != json.loads(policy_search.REFERENCE.read_bytes()):
        raise ValueError("Policy search cohort changed")
    reports = {int(k[5:]): v for k, v in data["records"].items() if k not in policy_search.EXAMPLES}
    narrow = json.loads((run / "registry.json").read_bytes())
    if screen.screen(narrow) != json.loads((HERE / "registry-results.json").read_bytes()):
        raise ValueError("Wrong marker registry screen")
    broad, mentions = registry_files(evidence)
    header, papers = corpus.read_cache(run / "policy/registry.jsonl.gz")
    if not all(d["snapshot"] == search["snapshot"] for d in (mentions, header)):
        raise ValueError("PubMed snapshots differ")
    return {
        "pubmed": search["snapshot"],
        "broad_registry_date": broad["version"]["dataTimestamp"],
        "marker_registry_date": narrow["version"]["dataTimestamp"],
        **trace(
            broad["studies"]["biliary"],
            narrow["studies"],
            mentions["links"],
            papers,
            reports,
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("evidence", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true")
    action.add_argument(
        "--ids", action="store_true", help="Print IDs for the private PubMed extract"
    )
    args = parser.parse_args()
    if args.ids:
        broad, mentions = registry_files(args.evidence)
        source, printed = directions(broad["studies"]["biliary"], mentions["links"])
        print(json.dumps(sorted({i for n, i in source | printed})))
        raise SystemExit(0)
    results = collect(args.run, args.evidence)
    if args.check:
        if results != json.loads((HERE / "policy-links.json").read_bytes()):
            raise ValueError("Registry and paper link comparison changed")
        print(
            f"Verified {results['pairs']} trial-paper pairs, {results['reports']} reports, "
            f"{results['marker_mentions']} marker matches."
        )
    else:
        print(json.dumps(results, indent=2))
