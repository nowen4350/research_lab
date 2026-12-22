"""Build private candidate lists from topics, an exclusion list and a read-only snapshot."""

import argparse
import hashlib
import heapq
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree

import duckdb

TOPICS = "18053304a8a507aed3d98ed63573738aabed38e17420798f466a8b5ee4275e32"
PRIOR = "8dc15382ae60fdf7f7306e238ee9c8390701997ad93988303c9735590af3d3c2"
SNAPSHOT = "full-pubmed26n1767-e21942ab6af869c6"
SKIP = [
    "Retracted Publication",
    "Retraction of Publication",
    "Expression of Concern",
    "Published Erratum",
]
WORD = re.compile("[a-z0-9]+")
ELIGIBLE = """year BETWEEN 1 AND 2018
    AND (coalesce(trim(title),'')<>'' OR coalesce(trim(abstract),'')<>'')
    AND NOT coalesce(list_has_any(publication_types,?),false)
    AND pmid NOT IN (SELECT pmid FROM prior)"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse(data):
    queries = {}
    for item in ElementTree.fromstring(data):
        ident = int(item.attrib["number"])
        anchors = set(
            WORD.findall((item.findtext("gene") + " " + item.findtext("treatment")).lower())
        )
        queries[ident] = (
            anchors,
            sorted(anchors | set(WORD.findall(item.findtext("disease").lower()))),
        )
    return queries


def stream(db):
    rows = db.execute("SELECT pmid,title,abstract FROM candidates")
    while block := rows.fetchmany(1024):
        for pmid, title, abstract in block:
            a = WORD.findall((title or "").lower())
            b = WORD.findall((abstract or "").lower())
            yield pmid, len(a) + len(b), a, b


def rank(db, queries):
    mapping = defaultdict(set)
    for topic, (anchors, _) in queries.items():
        for word in anchors:
            mapping[word].add(topic)
    keys = set(mapping)
    terms = set().union(*(set(q[1]) for q in queries.values()))
    # Boundaries match WORD. Tokenize only the smaller shared candidate pool.
    pattern = r"(^|[^a-z0-9])(" + "|".join(sorted(keys)) + r")([^a-z0-9]|$)"
    db.execute(
        "CREATE TEMP TABLE candidates AS SELECT pmid,title,abstract FROM articles WHERE "
        + ELIGIBLE
        + " AND regexp_matches(lower(concat_ws(' ',title,abstract)),?)",
        [SKIP, pattern],
    )
    freq = Counter()
    n = length = 0
    for _, size, a, b in stream(db):
        words = set(a + b)
        if not keys.isdisjoint(words):
            n += 1
            length += size
            freq.update(words & terms)
    if not n:
        raise ValueError("Empty index")
    avg = length / n
    idf = {w: math.log1p((n - c + 0.5) / (c + 0.5)) for w, c in freq.items()}
    heaps = {t: [] for t in queries}
    for pmid, size, a, b in stream(db):
        words = set(a + b)
        eligible = set().union(*(mapping[w] for w in words & keys))
        if not eligible:
            continue
        count = Counter(a + a + b)
        penalty = 1.2 * (0.25 + 0.75 * size / avg)
        scores = {w: idf[w] * count[w] * 2.2 / (count[w] + penalty) for w in words & terms}
        for t in eligible:
            score = sum(scores.get(w, 0) for w in queries[t][1])
            heap = heaps[t]
            pair = (score, -pmid)
            if len(heap) < 100:
                heapq.heappush(heap, pair)
            else:
                heapq.heappushpop(heap, pair)
    return {t: [-p for _, p in sorted(h, reverse=True)] for t, h in heaps.items()}, n


def exchange(original, refs, allowed):
    seeds = defaultdict(list)
    omit = set(original)
    for r, pmid in enumerate(original[:20], 1):
        for p in set(refs.get(pmid, [])) & allowed - omit:
            seeds[p].append(r)

    def key(p):
        return (-len(seeds[p]), -sum(Fraction(1, r) for r in seeds[p]), p)

    extra = sorted(seeds, key=key)[:20]
    revised = original[:80] + extra + original[80 : 100 - len(extra)]
    if len(set(original)) != 100 or len(set(revised)) != 100:
        raise ValueError("Incomplete ranking")
    return {"text": original, "references": revised, "new": len(extra)}


def run(db, queries, prior):
    db.execute("CREATE TEMP TABLE prior AS SELECT unnest(?) AS pmid", [prior])
    start = time.monotonic()
    ranked, n = rank(db, queries)
    print("text seconds", time.monotonic() - start, file=sys.stderr)
    start = time.monotonic()
    seeds = sorted({p for values in ranked.values() for p in values[:20]})
    refs = dict(
        db.execute(
            "SELECT pmid,coalesce(reference_pmids,[]) FROM articles "
            "SEMI JOIN (SELECT unnest(?) AS pmid) x USING(pmid)",
            [seeds],
        ).fetchall()
    )
    candidates = sorted({p for ids in refs.values() for p in ids if p is not None})
    allowed = {
        p
        for (p,) in db.execute(
            "SELECT pmid FROM articles SEMI JOIN (SELECT unnest(?) AS pmid) x USING(pmid) WHERE "
            + ELIGIBLE,
            [candidates, SKIP],
        ).fetchall()
    }
    print("graph lookup seconds", time.monotonic() - start, file=sys.stderr)
    return {str(t): exchange(row, refs, allowed) for t, row in ranked.items()}, dict(
        indexed=n, seeds=len(seeds), cited=len(candidates), eligible_cited=len(allowed)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    topics = (args.folder / "topics.xml").read_bytes()
    previous = (args.folder / "pmids.json").read_bytes()
    if digest(topics) != TOPICS or digest(previous) != PRIOR:
        raise ValueError("Unexpected inputs")
    queries = parse(topics)
    if len(queries) != 40:
        raise ValueError("Expected 40 topics")
    with duckdb.connect(
        str(args.database), read_only=True, config={"memory_limit": "5GB", "threads": 2}
    ) as db:
        snapshot = db.execute("SELECT id FROM snapshot").fetchone()[0]
        if snapshot != SNAPSHOT:
            raise ValueError(f"Unexpected snapshot {snapshot}")
        rankings, counts = run(db, queries, json.loads(previous))
    data = json.dumps(rankings, sort_keys=True).encode()
    with (args.folder / "rankings.json").open("xb") as handle:
        handle.write(data)
    print(
        json.dumps(
            dict(
                snapshot=snapshot,
                topics=TOPICS,
                excluded=PRIOR,
                rankings=digest(data),
                protocol=digest(Path(__file__).with_name("protocol.md").read_bytes()),
                **counts,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
