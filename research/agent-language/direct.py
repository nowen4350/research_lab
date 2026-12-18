"""Measure missing direct references in the unchanged 2020 selection using Crossref."""

import argparse
import json
import time
from datetime import UTC, datetime
from http.client import IncompleteRead
from itertools import batched
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pair_study import HERE, digest, read_records, write
from wider import selected


def retrieve(batch):
    params = {
        "filter": ",".join("doi:" + d for d in batch),
        "rows": len(batch),
        "select": "DOI,reference",
    }
    url = "https://api.crossref.org/works?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "ResearchLab/1.0 (bibliographic-replay)"})
    for attempt in range(4):
        time.sleep(1.25)  # One sequential request at a time on the public API.
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)["message"]["items"]
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            delay = exc.headers.get("Retry-After", "")
            time.sleep(max(5 * 2**attempt, int(delay) if delay.isdecimal() else 0))
        except (TimeoutError, ConnectionError, URLError, IncompleteRead):
            if attempt == 3:
                raise
            time.sleep(5 * 2**attempt)


def collect(dois, fetch=retrieve, checkpoints=None, *, targets=None):
    """Retain reference coverage and links to the specified DOI set."""
    wanted = set(dois)
    if not wanted or any(not d.startswith("10.") or "/" not in d or "," in d for d in wanted):
        raise ValueError("Expected a nonempty list of DOIs suitable for the Crossref filter")
    today = datetime.now(UTC).date().isoformat()
    requested = sorted(wanted)
    keep = wanted if targets is None else set(targets)
    if checkpoints:
        checkpoints.mkdir(exist_ok=True)
    matches = {}
    for batch in batched(requested, 12):
        if checkpoints:
            path = checkpoints / (digest([today, sorted(keep), batch]) + ".json")
            if path.exists():
                matches.update(json.loads(path.read_bytes()))
                continue
        found = {}
        for item in fetch(batch):
            doi = item["DOI"].strip().lower()
            if doi not in batch or doi in found:
                raise ValueError("Crossref returned an unexpected or repeated DOI")
            refs = {r["DOI"].strip().lower() for r in item.get("reference", []) if r.get("DOI")}
            found[doi] = {"has_doi_refs": bool(refs), "links": sorted(refs & keep)}
        if checkpoints:
            write(path, found)
        matches.update(found)
    if not matches:
        raise ValueError("No Crossref records found")
    result = {"retrieved": today, "requested": requested, "matched": matches}
    if targets is not None:
        result["targets"] = sorted(keep)
    return result


def inputs(folder, cache):
    snapshot, rows = selected(folder)
    key, papers = read_records(cache, 2025)
    if key != snapshot:
        raise ValueError("Different PubMed snapshots")
    endpoints = {i: papers[i] for _, _, pair, _ in rows for i in pair}
    dois = {i: p.doi.strip().lower() for i, p in endpoints.items() if p.doi}
    if len(set(dois.values())) != len(dois):
        raise ValueError("A DOI maps to multiple selected papers")
    return snapshot, rows, endpoints, dois


def compare(snapshot, rows, endpoints, dois, crossref, broader):
    """A direct DOI reference can refute a claim of absence. No match remains unresolved."""
    if crossref["requested"] != sorted(dois.values()):
        raise ValueError("The Crossref cache covers different endpoints")
    index = {d: i for i, d in dois.items()}
    pairs = {p for _, _, p, _ in rows}
    if not pairs or {tuple(r["pair"]) for r in broader} != pairs:
        raise ValueError("The wider scan and the selected pairs differ")
    prior = {tuple(r["pair"]) for r in broader if r["wider_prior"]}
    later = {tuple(r["pair"]) for r in broader if r["wider_later"]}

    def allowed(i, j):
        return i != j and endpoints[i].year >= endpoints[j].year

    control = {(i, j) for i in dois for j in endpoints[i].refs if j in dois and allowed(i, j)}
    if not control or any(tuple(sorted(p)) in pairs for p in control):
        raise ValueError("Expected known direct PubMed citations outside the selected pairs")
    links = set()
    with_refs = set()
    for doi, record in crossref["matched"].items():
        i = index[doi]
        if record["has_doi_refs"]:
            with_refs.add(i)
        for target in record["links"]:
            j = index[target]
            if allowed(i, j):
                links.add((i, j))
    if not links:
        raise ValueError("No DOI links among endpoints")
    direct = {tuple(sorted(link)) for link in links} & pairs
    missing = set()
    checkable = set()
    for pair in pairs:
        a, b = pair
        for i, j in ((a, b), (b, a)):
            if allowed(i, j):
                if not endpoints[i].refs:
                    missing.add(pair)
                if i in with_refs and j in dois:
                    checkable.add(pair)
    details = [
        {"citing": i, "cited": j, "doi": dois[i], "reference": dois[j]}
        for i, j in sorted(links)
        if tuple(sorted((i, j))) in direct
    ]
    first = next(
        (p for _, name, p, _ in rows if name == "both" and p in direct),
        next((p for _, _, p, _ in rows if p in direct), None),
    )
    summary = {
        "snapshot": snapshot,
        "crossref_date": crossref["retrieved"],
        "crossref_sha256": digest(crossref),
        "endpoints": len(endpoints),
        "dois": len(dois),
        "returned": len(crossref["matched"]),
        "with_doi_references": len(with_refs),
        "control_links": len(control),
        "control_recovered": len(control & links),
        "distinct_pairs": len(pairs),
        "missing_potential_source_list": len(missing),
        "both_dois": sum(a in dois and b in dois for a, b in pairs),
        "at_least_one_direction_with_doi_references": len(checkable),
        "direct": len(direct),
        "direct_from_empty_lists": len(
            {
                tuple(sorted((r["citing"], r["cited"])))
                for r in details
                if not endpoints[r["citing"]].refs
            }
        ),
        "direct_with_prior": len(direct & prior),
        "direct_without_prior_with_later": len((direct - prior) & later),
        "direct_without_prior_or_later": len(direct - prior - later),
        "direct_or_prior": len(direct | prior),
        "first_match": list(first) if first else None,
    }
    return summary, details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true", help="query Crossref for public DOIs")
    parser.add_argument("--check", action="store_true", help="compare with the saved run")
    parser.add_argument("--brief", action="store_true", help="omit individual matches")
    args = parser.parse_args()
    source = inputs(args.folder, args.cache)
    scope = json.loads((args.folder / "scope.json").read_bytes())
    if scope["snapshot"] != source[0]:
        raise ValueError("Different PubMed snapshots")
    broader = json.loads((args.folder / "scope-pairs.json").read_bytes())
    if digest(broader) != scope["details_sha256"]:
        raise ValueError("Wider witnesses do not match their summary")
    target = args.folder / "crossref.json"
    if args.fetch:
        if target.exists():
            raise FileExistsError(f"Use the existing {target} without --fetch")
        write(target, collect(source[-1].values(), checkpoints=args.folder / "crossref-batches"))
    data = json.loads(target.read_bytes())
    result, details = compare(*source, data, broader)
    if args.check and result != json.loads((HERE / "direct.json").read_bytes()):
        raise ValueError("The direct citation audit differs from the saved run")
    if args.brief:
        print(f"Found {result['direct']} direct links across {result['distinct_pairs']} pairs.")
    else:
        print(json.dumps({"summary": result, "matches": details}, indent=2))


if __name__ == "__main__":
    main()
