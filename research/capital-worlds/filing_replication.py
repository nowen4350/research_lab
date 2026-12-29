"""Pre-retrieval sampling and conditional probabilities for additional applications."""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from filing_download import pack, pilot, private, public_id, retrieve, select
from filing_inputs import HERE, LOCAL, checked, concordance, pages, sha, tariff_lines
from filing_lock import digest, dump, require
from filing_posts import histories, requests

LOCK = HERE / "filing-replication-lock.json"
ODDS = 3


def weight(y):
    return ODDS if y else 1


def assignment(n, grants, claims, hits, *, odds=ODDS):
    """Log probability of one assignment. Holdings fixed before any responses."""
    lower = max(0, claims - (n - grants))
    upper = min(grants, claims)
    if not 0 <= grants <= n or not lower <= hits <= upper:
        raise ValueError("Invalid group margins")
    total = sum(
        math.comb(grants, j) * math.comb(n - grants, claims - j) * odds**j
        for j in range(lower, upper + 1)
    )
    return hits * math.log(odds) - math.log(total)


@dataclass
class Frame:
    listing: int
    code: list
    same: list
    union: list


def frame(n, rows, example):
    excluded = {r.post.doc for r in select(n, rows, example)}
    fresh = [r for r in rows if r.post.doc not in excluded and public_id(n, r.post) != example]
    by_code = defaultdict(dict)
    by_pair = defaultdict(lambda: defaultdict(list))
    for r in sorted(fresh, key=lambda a: (a.post.day, a.post.doc)):
        post = r.post
        if r.initial == (n == 1):
            by_code[post.code].setdefault(post.name, r)
        by_pair[post.pair][post.label].append(r)
    code = [
        list(group.values())
        for _, group in sorted(by_code.items())
        if len({r.post.label for r in group.values()}) == 2
    ]

    def order(row):
        text = "filing-repeat-v1/" + public_id(n, row.post)
        return hashlib.sha256(text.encode("ascii")).digest()

    same = [
        [sorted(group[c], key=order)[:5] for c in (0, 1)]
        for _, group in sorted(by_pair.items())
        if set(group) == {0, 1}
    ]
    unique = {r.post.doc: r for group in code for r in group}
    unique.update({r.post.doc: r for pair in same for side in pair for r in side})
    if not unique or unique.keys() & excluded:
        raise ValueError("Invalid or overlapping selection")
    return Frame(n, code, same, [unique[j] for j in sorted(unique)])


def lock(frames):
    def tagged(n, rows):
        return [(public_id(n, r.post), weight(r.post.label)) for r in rows]

    record = {}
    for f in frames:
        n = f.listing
        record[str(n)] = {
            "code_groups": len(f.code),
            "code_docs": sum(map(len, f.code)),
            "pair_groups": len(f.same),
            "pair_docs": sum(len(side) for pair in f.same for side in pair),
            "unique": len(f.union),
            "code_weights": digest([tagged(n, v) for v in f.code]),
            "pair_weights": digest([[tagged(n, v) for v in pair] for pair in f.same]),
            "union": digest(tagged(n, f.union)),
        }
    files = (
        "filing-replication-protocol.md",
        "filing_replication.py",
        "filing_download.py",
        "filing_forms.py",
        "filing_posts.py",
        "filing-claims-lock.json",
        "filing-document-lock.json",
    )
    return {
        "definition": "Conditional odds of no reported source on a grant versus a denial",
        "odds": ODDS,
        "lists": record,
        "recipe": digest({k: sha(HERE / k) for k in files}),
    }


def assemble(root):
    eligibility = tariff_lines({n: pages(root, f"action{n}") for n in (1, 2)})
    schedule = concordance(checked(root, "IMDB1804.ZIP"))
    frames = []
    for n in (1, 2):
        menu = [SimpleNamespace(code=c) for c in schedule if c[:8] in eligibility[n]]
        rows = histories(requests(root, n, decisions=True), menu, n)
        frames.append(frame(n, rows, pilot(root, n)))
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    parser.add_argument("--download-list", type=int, choices=(1, 2))
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    frames = assemble(args.root)
    seal = lock(frames)
    n = args.download_list
    if not n:
        print(dump(seal))
        return
    require(LOCK, seal)
    if not args.private:
        parser.error("Need an explicit private destination")
    folder = private(args.private / f"extra{n}")
    path = private(args.private / f"replica{n}.tar.xz")
    if path.exists():
        raise FileExistsError("Do not overwrite an existing bundle")
    ids = [public_id(n, r.post) for r in frames[n - 1].union]
    records = retrieve(folder, ids)
    if not any(r["status"] == "pdf" for r in records):
        raise ValueError("No PDF evidence")
    pack(folder, records, path)
    print(
        json.dumps(
            {
                "path": str(LOCAL / path.name),
                "bytes": path.stat().st_size,
                "sha256": sha(path),
                "documents": len(records),
            }
        )
    )


if __name__ == "__main__":
    main()
