"""Recover broad industry labels from reported air releases, in memory."""

import csv
import gzip
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from data.registries.sources import MANIFEST, verify

HERE = Path(__file__).parent


def profiles(rows):
    links = {}
    sectors = defaultdict(set)
    signals = defaultdict(set)
    owner = {}

    def root(t):
        while links[t] != t:
            links[t] = links[links[t]]
            t = links[t]
        return t

    for r in rows:
        site = r[1]
        if not site or r[0] != "2024":
            raise ValueError("unexpected TRI row")
        links.setdefault(site, site)
        sectors[site].add(r[29][:3])
        for field, kind in [(2, "registry"), (3, "name"), (16, "name"), (19, "name")]:
            value = re.sub("[^A-Z0-9]", "", r[field].upper())
            if value not in ("", "NA", "NONE", "UNKNOWN", "NOTAPPLICABLE", "0"):
                a, b = sorted((root(site), root(owner.setdefault((kind, value), site))))
                links[b] = a
        if r[38] and any(float(v) > 0 for v in r[51:53] if v not in ("", "NA")):
            signals[site].add(r[38])
    data = []
    for site, labels in sorted(sectors.items()):
        if len(labels) == 1 and next(iter(labels))[:2] in {"31", "32", "33"}:
            data.append((root(site), tuple(sorted(signals[site])), next(iter(labels))))
    return data, len(sectors)


def fit(train):
    totals = Counter()
    counts = defaultdict(Counter)
    hits = defaultdict(Counter)
    vocab = set()
    for _, xs, y in train:
        totals[y] += 1
        counts[len(xs)][y] += 1
        hits[y].update(xs)
        vocab.update(xs)

    def pick(c):
        return min(c, key=lambda y: (-c[y], y))

    majority = pick(totals)

    def predict(xs):
        size = pick(counts[len(xs)]) if len(xs) in counts else majority

        def score(y):
            return math.log(totals[y]) + sum(
                math.log((hits[y][x] + 1) / (totals[y] + 2)) for x in xs if x in vocab
            )

        return majority, size, min(totals, key=lambda y: (-score(y), y))

    return predict


def forecast(data):
    out = []
    rng = random.Random(51)
    for fold in range(5):
        train, test = [], []
        for row in data:
            (
                test if int(hashlib.sha256(row[0].encode()).hexdigest(), 16) % 5 == fold else train
            ).append(row)
        predict = fit(train)
        bins = defaultdict(list)
        for _, xs, _ in test:
            bins[len(xs)].append(xs)
        for values in bins.values():
            rng.shuffle(values)
        seen = {xs for _, xs, _ in train}
        for group, xs, y in test:
            preds = (*predict(xs), predict(bins[len(xs)].pop())[2])
            out.append((group, xs, xs in seen, preds, y))
    return out


def digest(rows):
    return hashlib.sha256(json.dumps([r[:-1] for r in rows]).encode()).hexdigest()


def summarize(rows):
    signatures = defaultdict(Counter)
    groups = defaultdict(list)
    matched = Counter()
    macro = defaultdict(Counter)
    for g, xs, _, preds, y in rows:
        signatures[xs][y] += 1
        groups[g].append(int(preds[2] == y) - int(preds[1] == y))
        for i, p in enumerate(preds):
            matched[i] += int(p == y)
            macro[y][i] += int(p == y)
        macro[y][4] += 1
    sizes = [(sum(vals), len(vals)) for vals in groups.values()]
    rng = random.Random(19)
    draws = []
    for _ in range(1000):
        d, n = zip(*rng.choices(sizes, k=len(sizes)), strict=True)
        draws.append(sum(d) / sum(n))
    draws.sort()
    return dict(
        n=len(rows),
        groups=len(groups),
        classes=len(macro),
        correct=[matched[i] for i in range(4)],
        balanced=[
            round(sum(c[i] / c[4] for c in macro.values()) / len(macro), 5) for i in range(4)
        ],
        gain_interval=[round(draws[i], 5) for i in [25, 974]],
        ambiguous=sum(sum(c.values()) for c in signatures.values() if len(c) > 1),
        ceiling=sum(max(c.values()) for c in signatures.values()),
    )


def main():
    name = "tri-2024.csv.gz"
    path = verify(Path(sys.argv[1]) / "registries" / name, json.loads(MANIFEST.read_text())[name])
    with gzip.open(path, "rt") as f:
        reader = csv.reader(f)
        next(reader)
        data, n = profiles(reader)
    rows = forecast(data)
    if sys.argv[2] == "freeze":
        print(digest(rows))
        return
    if digest(rows) != (HERE / "air.sha256").read_text().strip():
        raise ValueError("forecast drift")
    pos = [r for r in rows if r[1]]
    result = dict(
        total=n,
        manufacturing=len(rows),
        positive=summarize(pos),
        single=summarize([r for r in pos if len(r[1]) == 1]),
        multiple=summarize([r for r in pos if len(r[1]) > 1]),
        novel=summarize([r for r in pos if not r[2]]),
    )
    raw = json.dumps(result, indent=2) + "\n"
    if sys.argv[2] == "--check" and raw != (HERE / "air.json").read_text():
        raise ValueError("aggregate drift")
    print(raw, end="")


if __name__ == "__main__":
    main()
