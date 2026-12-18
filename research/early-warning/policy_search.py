"""Capture complete local PubMed searches and check the marginal value of wording changes."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "policy-results.json"
BASE = {"cca": "ctDNA cholangiocarcinoma recurrence", "biliary": 'ctDNA "biliary tract" recurrence'}
MARKERS = {"ct": "ctDNA", "long": '"circulating tumor DNA"', "uk": '"circulating tumour DNA"'}
SITES = {"cca": "cholangiocarcinoma*", "bt": '"biliary tract"'}
TIMES = {"recur": "recurr*", "relapse": "relaps*", "post": "postoperativ*"}
GRID = {
    f"{m}-{s}-{t}": " ".join([MARKERS[m], SITES[s], TIMES[t]])
    for m, s, t in product(MARKERS, SITES, TIMES)
}
# Design examples selected separately. They must never contribute to search coverage.
EXAMPLES = {"pmid:40055522", "pmid:41124204", "pmid:42260101"}
FIELDS = (
    "ref",
    "source",
    "snapshot",
    "year",
    "title",
    "abstract",
    "has_abstract",
    "types",
    "flagged",
)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def capture(request):
    searches = {}
    refs = set(EXAMPLES)
    for key, q in (BASE | GRID).items():
        result = request(
            "search",
            q,
            "--source",
            "pubmed",
            "--scope",
            "abstract",
            "--limit",
            "40" if key in BASE else "100",
        )
        searches[key] = result
        refs.update(row["ref"] for row in result["hits"])
    records = {}
    for ref in sorted(refs):
        row = request("show", ref)
        records[ref] = {k: row[k] for k in FIELDS}
    return {"searches": searches, "records": records}


def validate(data):
    """Fail on truncation, duplicate results, changed filters or misaligned records."""
    searches, records = data["searches"], data["records"]
    if set(searches) != BASE.keys() | GRID.keys():
        raise ValueError("Missing or unexpected query")
    sets = {}
    snapshots = set()
    for key, q in (BASE | GRID).items():
        result = searches[key]
        params = dict(
            q=q,
            source="pubmed",
            scope="abstract",
            after=None,
            before=None,
            order="newest",
            available=False,
            limit=40 if key in BASE else 100,
            offset=0,
        )
        if result["query"] != params or set(result["sources"]) != {"pubmed"}:
            raise ValueError("Unexpected query conditions")
        source = result["sources"]["pubmed"]
        snapshots.add(source["snapshot"])
        hits = result["hits"]
        refs = {r["ref"] for r in hits}
        if not (len(refs) == len(hits) == result["total"] == source["total"] <= params["limit"]):
            raise ValueError(f"Incomplete or duplicate results for {q}")
        for row in hits:
            ref = row["ref"]
            if ref not in records or any(
                row[k] != records[ref][k]
                for k in ("year", "source", "title", "has_abstract", "flagged")
            ):
                raise ValueError("Hit does not match the source record")
        sets[key] = refs
    union = set.union(*sets.values())
    if not union or union & EXAMPLES or set(records) != union | EXAMPLES:
        raise ValueError("Empty search, missing input or examples mixed into the study")
    for ref, row in records.items():
        snapshots.add(row["snapshot"])
        if (
            not re.fullmatch(r"pmid:[1-9][0-9]*", ref)
            or row["ref"] != ref
            or row["source"] != "pubmed"
            or row["flagged"] is not False
            or bool(row["abstract"]) != row["has_abstract"]
            or not row["title"]
        ):
            raise ValueError(f"Review source {ref}")
    if len(snapshots) != 1 or not all(snapshots):
        raise ValueError("Mixed snapshots")
    return snapshots.pop(), sets


def coverage(groups):
    """Maximize unique records. Break ties by fewer returned rows, then query names."""
    target = set.union(*groups.values())
    if not target:
        raise ValueError("No records in the expanded search")
    names = sorted(k for k, ids in groups.items() if ids)
    frontier = []
    for k in range(1, len(names) + 1):
        options = (
            (-len(set.union(*(groups[i] for i in keys))), sum(len(groups[i]) for i in keys), keys)
            for keys in combinations(names, k)
        )
        negative, rows, keys = min(options)
        frontier.append(dict(queries=k, unique=-negative, rows=rows, keys=list(keys)))
        if -negative == len(target):
            break
    return frontier


def summarize(data):
    snapshot, sets = validate(data)
    base = set.union(*(sets[k] for k in BASE))
    expanded = set.union(*(sets[k] for k in GRID))
    ids = base | expanded
    papers = [data["records"][key] for key in sorted(ids)]
    types = Counter(t for p in papers for t in p["types"])
    randomized = re.compile(r"\brandomi[sz]\w*", re.I)
    return {
        "snapshot": snapshot,
        "queries": {k: {"query": q, "hits": len(sets[k])} for k, q in (BASE | GRID).items()},
        "input_sha256": digest(
            {
                "results": {k: sorted(ids) for k, ids in sets.items()},
                "records": data["records"],
            }
        ),
        "examples_outside_search": sorted(EXAMPLES),
        "base_unique": len(base),
        "expanded_unique": len(expanded),
        "expanded_rows": sum(len(sets[k]) for k in GRID),
        "new": len(expanded - base),
        "lost": len(base - expanded),
        "unique": len(ids),
        "with_abstract": sum(p["has_abstract"] for p in papers),
        "randomization_word": sum(
            bool(randomized.search(f"{p['title']} {p['abstract']}")) for p in papers
        ),
        "trial_tag": types["Randomized Controlled Trial"],
        "review_tag": types["Review"],
        "coverage": coverage({k: sets[k] for k in GRID}),
    }


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Private policy-input.json")
    parser.add_argument("--collect", action="store_true", help="Search the installed local library")
    parser.add_argument("--papers", help="Use this local launcher instead of python -m papers")
    parser.add_argument(
        "--check", action="store_true", help="Compare against the published summary"
    )
    args = parser.parse_args()
    if args.papers and not args.collect:
        parser.error("--papers needs --collect")
    if args.collect:
        if args.cache.exists():
            parser.error("Keep previous inputs. Choose a new path.")
        command = [args.papers] if args.papers else [sys.executable, "-m", "papers"]

        def request(*parts):
            return json.loads(subprocess.check_output([*command, "--json", *parts]))

        data = capture(request)
        result = summarize(data)
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        with args.cache.open("x") as f:
            json.dump(data, f)
    else:
        result = summarize(json.loads(args.cache.read_bytes()))
    if args.check:
        if result != json.loads(REFERENCE.read_bytes()):
            raise ValueError("Review changes in the search, records or analysis")
        print(
            f"Verified {len(result['queries'])} searches, {result['unique']} distinct reports, "
            f"{result['with_abstract']} abstracts and {len(EXAMPLES)} external design examples."
        )
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
