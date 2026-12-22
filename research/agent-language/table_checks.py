"""Two tabular readers. Only training labels enter fit and ranking."""

import argparse
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

REV = "2ab782ba42b5808076ac91fec846473aa5315a79"
HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[1] / ".local/table-audit/source.zip"
ROOT = f"Table-Fact-Checking-{REV}/"
CUE = set(
    [
        "no",
        "never",
        "not",
        "none",
        "only",
        "most",
        "more",
        "less",
        "fewer",
        "least",
        "highest",
        "lowest",
        "first",
        "last",
        "than",
        "every",
        "all",
    ]
)
STOP = set(
    [
        "a",
        "an",
        "in",
        "is",
        "the",
        "and",
        "of",
        "for",
        "at",
        "by",
        "or",
        "was",
        "were",
        "had",
        "as",
        "with",
        "that",
        "on",
        "from",
        "to",
        "has",
        "have",
        "are",
        "there",
    ]
)
TOKEN = re.compile(r"[a-z]+|[0-9]+")


def normalized(text):
    return " ".join(text.lower().split())


@dataclass
class Batch:
    page: str
    family: int
    rows: list
    items: list


def read(path):
    digest = hashlib.sha256()
    with ZipFile(path) as z:

        def member(key):
            data = z.read(ROOT + key)
            digest.update(key.encode() + b"\0" + hashlib.sha256(data).digest())
            return data

        def ids(key):
            return set(json.loads(member(f"data/{key}_id.json")))

        pages = json.loads(member("data/table_to_page.json"))
        train, test = ids("train"), ids("test")
        if train & test:
            raise ValueError("Overlap by table")
        known = {k: doc[1].strip() for k, doc in pages.items() if doc[1] and doc[1].strip()}
        test_pages = {known[k] for k in test if k in known}
        overlap = {k for k in train if known.get(k) in test_pages}
        dataset = {}
        for family in (1, 2):
            data = json.loads(member(f"collected_data/r{family}_training_all.json"))
            if dataset.keys() & data.keys():
                raise ValueError("Multiple collection rounds")
            dataset.update({k: (family, *v[:2]) for k, v in data.items()})
        held = {normalized(s) for k in test if k in known for s in dataset[k][1]}
        training = []
        batches = []
        labels = {}
        repeats = 0
        for k in sorted(((train | test) & known.keys()) - overlap):
            family, sentences, answers = dataset[k]
            table = member("data/all_csv/" + k).decode().lower().splitlines()
            items = []
            for i, (sentence, label) in enumerate(zip(sentences, answers, strict=True)):
                text = normalized(sentence)
                if k in train and text in held:
                    repeats += 1
                    continue
                ident = f"{k}/{i}"
                if k in train:
                    items.append((ident, text, label))
                else:
                    items.append((ident, text, None))
                    labels[ident] = label
            if items:
                (training if k in train else batches).append(Batch(known[k], family, table, items))
        stats = dict(
            digest=digest.hexdigest(),
            train_unmapped=len(train - known.keys()),
            test_unmapped=len(test - known.keys()),
            excluded_tables=len(overlap),
            excluded_claims=repeats,
            retained_train=len(training),
            retained_test=len(batches),
            test_pages=len(test_pages),
            train_claims=sum(len(b.items) for b in training),
            test_claims=len(labels),
        )
    return training, batches, labels, stats


def bucket(k, n):
    return 3 if n and k == n else 2 if n and k * 4 >= 3 * n else int(k > 0)


def tokens(text):
    return [s for s in TOKEN.findall(text) if s not in STOP]


def rough(text, vocab):
    words = set(tokens(text))
    digits = {w for w in words if w.isdigit()}
    other = words - digits
    return (min(2, len(digits - vocab)), bucket(len(other & vocab), len(other)), bool(words & CUE))


def pairs(words):
    return set(zip(words, words[1:], strict=False))


def structure(rows):
    words = [tokens(row) for row in rows]
    return [set(row) for row in words[1:]], set().union(*(pairs(row) for row in words))


def finer(text, detail):
    rows, bigrams = detail
    words = tokens(text)
    terms = set(words) - CUE
    best = max((len(terms & row) for row in rows), default=0)
    phrase = pairs(words)
    return bucket(best, len(terms)), best >= 2, bucket(len(phrase & bigrams), len(phrase))


def fit(training):
    coarse = defaultdict(lambda: [0, 0])
    refine = defaultdict(lambda: [0, 0])
    for batch in training:
        vocab = set(tokens(" ".join(batch.rows)))
        detail = structure(batch.rows)
        for _, text, y in batch.items:
            key = rough(text, vocab)
            for bin_ in (coarse[key], refine[key, finer(text, detail)]):
                bin_[0] += y
                bin_[1] += 1
    return dict(coarse), dict(refine)


def predict(model, test):
    coarse, refine = model
    scores = {}
    start = time.perf_counter()
    for batch in test:
        vocab = set(tokens(" ".join(batch.rows)))
        for i, text, label in batch.items:
            if label is not None:
                raise ValueError("Test labels visible to ranker")
            key = rough(text, vocab)
            a, n = coarse.get(key, (0, 0))
            scores[i] = (key, (1 + a) / (2 + n))
    first = time.perf_counter()
    output = {}
    for batch in test:
        detail = structure(batch.rows)
        for i, text, _ in batch.items:
            key, p = scores[i]
            a, n = refine.get((key, finer(text, detail)), (0, 0))
            output[i] = (p, (a + 20 * p) / (n + 20))
    print(
        "first and incremental seconds", first - start, time.perf_counter() - first, file=sys.stderr
    )
    return output


def call(p):
    return None if 0.45 <= p <= 0.55 else int(p > 0.55)


def priority(i, tag):
    return hashlib.sha256(f"tab-v1/{tag}/{i}".encode()).digest()


def queues(scores):
    k = len(scores) // 5
    if not k:
        raise ValueError("Empty budget")
    uncertainty = sorted(scores, key=lambda i: (abs(scores[i][0] - 0.5), priority(i, "tie")))
    front = uncertainty[: 4 * k // 5]
    tail = sorted(
        uncertainty[len(front) :], key=lambda i: (call(scores[i][0]) is None, priority(i, "extra"))
    )
    answers = [i for i in scores if call(scores[i][0]) is not None]
    return dict(
        uncertain=uncertainty[:k],
        random=sorted(scores, key=lambda i: priority(i, "uniform"))[:k],
        split=front + tail[: k - len(front)],
        audit=sorted(answers, key=lambda i: priority(i, "audit"))[: len(answers) // 10],
    )


def seal(path):
    start = time.perf_counter()
    train, test, labels, counts = read(path)
    print("read seconds", time.perf_counter() - start, file=sys.stderr)
    scores = predict(fit(train), test)
    lists = queues(scores)
    raw = json.dumps([scores, lists], sort_keys=True).encode()
    lock = dict(
        revision=REV,
        source=counts,
        protocol=hashlib.sha256((HERE / "table-protocol.md").read_bytes()).hexdigest(),
        decisions=hashlib.sha256(raw).hexdigest(),
        sizes={k: len(v) for k, v in lists.items()},
    )
    return lock, test, labels, scores, lists


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=DEFAULT)
    print(json.dumps(seal(parser.parse_args().path)[0], indent=2))
