"""Rank applicant portfolios for review. Keep individual predictions in memory."""

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

from data.collections import cache

HERE = Path(__file__).parent
LOCK = Path("data/collections/patents-v1.json")
RULES = {
    "layup": r"\b(?:lay[ -]?up|fiber placement|fibre placement|ply placement|tape laying)\b",
    "curing": r"\b(?:curing|autoclaves?|vulcanization)\b",
    "drilling": r"\b(?:drilling|drill bits?)\b",
    "welding": r"\b(?:weld(?:ing|ed|s)?|brazing)\b",
    "additive": r"\b(?:additive manufactur\w*|3[ -]?d print\w*|three.dimensional print\w*)\b",
    "molding": r"\b(?:moulding|molding|injection mou?ld\w*)\b",
    "coating": r"\b(?:coating[s]?|electroplating|anodizing)\b",
    "lithography": r"\b(?:photolithograph\w*|lithograph\w*)\b",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in RULES.items()}
PILOT = re.compile(r"\b(boeing|airbus|toray|hexcel|gulfstream|embraer|bombardier|textron)\b")


def key(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text or "").casefold()))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def load(root):
    lock = json.loads(LOCK.read_bytes())
    with duckdb.connect(str(cache.database(root, lock)), read_only=True) as db:
        rows = db.sql("""SELECT applicant, application_id,title,
            regexp_extract(upper(cpc[1]),'^[A-HY][0-9]{2}[A-Z]') FROM patents""").fetchall()
    if len(rows) != lock["counts"]["patents"]:
        raise ValueError("Patent count changed")
    return rows


def split(rows):
    groups = defaultdict(list)
    for name, number, title, code in rows:
        label = key(name)
        if label and title and title.strip() and not PILOT.search(label):
            groups[label].append((digest(number), code or "", title))
    train = []
    features = {}
    unseen = {}
    for name, items in groups.items():
        if int(digest(name), 16) % 3:
            train.extend(items)
        elif len(items) >= 4:
            items.sort()
            features[name] = [c for _, c, _ in items[::2]]
            unseen[name] = [title for _, _, title in items[1::2]]
    return train, features, unseen


def topics(title):
    return [k for k, p in PATTERNS.items() if p.search(title)]


def rank(train, features, budget=10):
    if len(features) < budget or not train:
        raise ValueError("Insufficient portfolios")
    support = Counter()
    hits = defaultdict(Counter)
    for _, code, title in train:
        support[code] += 1
        for t in topics(title):
            hits[t][code] += 1
    queues = {}
    for topic in RULES:
        prior = hits[topic].total() / len(train)
        rates = {c: (hits[topic][c] + 20 * prior) / (n + 20) for c, n in support.items() if c}
        eligible = [c for c in rates if support[c] >= 50]
        best = min(eligible, key=lambda c: (-rates[c], c))

        def order(score):
            return sorted(
                features, key=lambda label: (-score(features[label]), -len(features[label]), label)
            )[:budget]

        queues[topic] = {
            "volume": order(len),
            "one_code": order(lambda codes, b=best: codes.count(b)),
            "pooled": order(
                lambda codes, r=rates, p=prior: sum(r.get(c, p) for c in sorted(codes))
            ),
        }
    return queues


def seal(train, features, queues):
    return dict(
        source=digest(LOCK.read_text()),
        protocol=digest((HERE / "patent-protocol.md").read_text()),
        script=digest(Path(__file__).read_text()),
        training=len(train),
        queries=len(features),
        predictions=digest(json.dumps(queues, sort_keys=True)),
    )


def score(unseen, queues):
    labels = {
        name: Counter(t for title in titles for t in topics(title))
        for name, titles in unseen.items()
    }
    result = {}
    for topic, methods in queues.items():
        result[topic] = {}
        for method, names in {"all": list(unseen), **methods}.items():
            result[topic][method] = dict(
                positive=sum(labels[n][topic] > 0 for n in names),
                mentions=sum(labels[n][topic] for n in names),
                filings=sum(len(unseen[n]) for n in names),
            )
    return result


def run(root, phase):
    train, features, unseen = split(load(root))
    queues = rank(train, features)
    lock = seal(train, features, queues)
    if phase == "freeze":
        return lock
    if lock != json.loads((HERE / "patent-lock.json").read_text()):
        raise ValueError("Changed predictions or inputs")
    result = score(unseen, queues)
    if phase == "check" and result != json.loads((HERE / "patent-results.json").read_text()):
        raise ValueError("Changed results")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("phase", choices=["freeze", "score", "check"])
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    print(json.dumps(run(args.root, args.phase), indent=2))
