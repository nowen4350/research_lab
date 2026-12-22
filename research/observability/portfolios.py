"""Exploratory transfer of earlier patent classifications to TRI groups."""

import csv
import gzip
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

from data.registries.sources import MANIFEST, verify

sys.path.extend(["research/company-evidence", "research/material-paths"])
from air import fit, profiles
from history_files import files
from patent_topics import key


def panel(root):
    name = "tri-2024.csv.gz"
    path = verify(root / "registries" / name, json.loads(MANIFEST.read_text())[name])
    with gzip.open(path, "rt") as stream:
        reader = csv.reader(stream)
        next(reader)
        rows = list(reader)
    labels = defaultdict(set)
    parents = defaultdict(set)
    for r in rows:
        labels[r[1]].add(r[29][:3])
        if key(r[16]) not in {"", "na", "none", "unknown"}:
            parents[r[1]].add(key(r[16]))
    sites = [
        s
        for s in sorted(labels)
        if len(labels[s]) == 1 and next(iter(labels[s]))[:2] in {"31", "32", "33"}
    ]
    data, _ = profiles(rows)
    groups = defaultdict(set)
    for s, (g, _, y) in zip(sites, data, strict=True):
        if y not in labels[s]:
            raise ValueError("site ordering")
        groups[g].update(parents[s])
    return data, groups


def patents(root, wanted):
    out = defaultdict(Counter)
    with duckdb.connect(config={"threads": 3}) as db:
        for path in files(root / "patents-history"):
            if Path(path).name.startswith("2024-"):
                continue
            for name, code, n in db.execute(
                """SELECT m.firstApplicantName,
            upper(substr(m.cpcClassificationBag[1],1,4)) c, count(*)
            FROM (SELECT applicationMetaData m FROM read_parquet(?))
            WHERE try_cast(m.earliestPublicationDate AS DATE)<DATE '2024-01-01'
            AND regexp_full_match(
                upper(substr(m.cpcClassificationBag[1],1,4)), '[A-HY][0-9]{2}[A-Z]')
            GROUP BY 1,2""",
                [str(path)],
            ).fetchall():
                k = key(name)
                if k in wanted:
                    out[k][code] += n
    return out


def top(counter):
    return min(counter, key=lambda k: (-counter[k], k))


def evaluate(data, matched):
    rng = random.Random(23)
    shuffled = {}
    for band in sorted({b for b, _ in matched.values()}):
        ids = sorted(g for g, (b, _) in matched.items() if b == band)
        codes = [matched[g][1] for g in ids]
        rng.shuffle(codes)
        shuffled.update(zip(ids, codes, strict=True))
    scored = []
    for f in range(5):
        train, test = [], []
        for row in data:
            (
                test if int(hashlib.sha256(row[0].encode()).hexdigest(), 16) % 5 == f else train
            ).append(row)
        model = fit(train)
        seen = {xs for _, xs, _ in train}
        tables = [defaultdict(Counter) for _ in range(3)]

        def features(g):
            return (*matched[g], shuffled[g])

        for g, _, y in train:
            if g in matched:
                for table, x in zip(tables, features(g), strict=True):
                    table[x][y] += 1
        for g, xs, y in test:
            if not xs:
                continue
            air = model(xs)[2]
            guesses = [air]
            if g in matched:
                for table, x in zip(tables, features(g), strict=True):
                    guesses.append(top(table[x]) if x in table else air)
            scored.append((g, xs not in seen, y, guesses))
    result = []
    for novel in [False, True]:
        pool = [r for r in scored if not novel or r[1]]
        subset = [r for r in pool if r[0] in matched]
        deltas = defaultdict(list)
        for g, _, y, p in subset:
            deltas[g].append(int(y == p[2]) - int(y == p[0]))
        pairs = [(sum(u), len(u)) for u in deltas.values()]
        rnd = random.Random(520)

        def ratio(sample):
            return sum(a for a, b in sample) / sum(b for a, b in sample)

        draws = sorted(ratio(rnd.choices(pairs, k=len(pairs))) for _ in range(1000))
        result.append(
            dict(
                eligible=len(pool),
                interval=[round(draws[i], 4) for i in (25, 974)],
                equal_group_gain=round(sum(a / b for a, b in pairs) / len(pairs), 4),
                best_group_net=max(a for a, b in pairs),
                matched=len(subset),
                groups=len({r[0] for r in subset}),
                correct=[sum(y == p[i] for _, _, y, p in subset) for i in range(4)],
            )
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    data, groups = panel(root)
    names = {g: next(iter(v)) for g, v in groups.items() if len(v) == 1}
    counts = patents(root, set(names.values()))
    matches = {
        g: (counts[k].total().bit_length(), top(counts[k])) for g, k in names.items() if counts[k]
    }
    print(json.dumps(evaluate(data, matches), indent=2))
