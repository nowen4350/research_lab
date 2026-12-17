"""Costed reading of NIST's judged pools. See protocol.md for the frozen comparison."""

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from random import Random
from statistics import mean
from xml.etree import ElementTree as ET

from corpus import read_cache
from retrieval import index, lexical, tokens
from trec_source import QRELS

PAYOFF = (0.0, 0.25, 1.0)
POLICIES = ("disease", "genes", "value", "linked")
PRICES = (0.01, 0.05, 0.10)


@dataclass
class Case:
    year: int
    number: int
    disease: str
    gene: str
    labels: dict[int, int]

    @property
    def key(self):
        return f"{self.year}-{self.number:02d}"


def cases(folder, records):
    groups = {}
    for year in QRELS:
        for topic in ET.parse(folder / f"topics{year}.xml").getroot():
            n = int(topic.attrib["number"])
            groups[year, n] = Case(
                year, n, topic.findtext("disease").lower(), topic.findtext("gene").lower(), {}
            )
    counts = defaultdict(Counter)
    for year, filename in QRELS.items():
        for line in (folder / filename).read_text().splitlines():
            n, _, ident, grade = line.split()
            counts[year]["judgments"] += 1
            if not ident.isdigit():
                counts[year]["non_numeric"] += 1
                continue
            pmid = int(ident)
            if pmid not in records:
                counts[year]["unavailable"] += 1
                continue
            labels = groups[year, int(n)].labels
            if pmid in labels or int(grade) not in range(3):
                raise ValueError("Duplicate or invalid judgment")
            labels[pmid] = int(grade)
            counts[year]["available"] += 1
    training, testing = separate(list(groups.values()), counts)
    return training, testing, counts


def separate(groups, counts):
    testing = [q for q in groups if q.year == 2019]
    reserved = {i for q in testing for i in q.labels}
    training = []
    for q in groups:
        if q.year >= 2019:
            continue
        overlap = q.labels.keys() & reserved
        counts[q.year]["purged"] += len(overlap)
        labels = {i: y for i, y in q.labels.items() if i not in reserved}
        if labels:
            training.append(Case(q.year, q.number, q.disease, q.gene, labels))
    if not training or not testing or any(not q.labels for q in testing):
        raise ValueError("Empty fitting or assessment pool")
    return training, testing


def features(paper, disease, gene, rank):
    """Sparse proxies for the disease and alteration, with no study-specific rules."""
    chunks = [set(tokens(s)) for s in re.split(r"[.?!]\s+|\n", paper.text)]
    words = set.union(*chunks)
    site = bool(disease & words)
    coverage = 2 if gene <= words else int(bool(gene & words))
    together = any(disease & chunk and gene & chunk for chunk in chunks)
    position = 0 if rank <= 5 else 1 if rank <= 20 else 2
    return (site, coverage), position, together


def candidates(records, q):
    ids = set(q.labels)
    disease, gene = set(tokens(q.disease)), set(tokens(q.gene))
    postings = index(records, ids, disease | gene)
    d = lexical(postings, q.disease)
    joint = lexical(postings, q.disease + " " + q.gene)
    by_site = sorted(d, key=lambda i: (-d[i], i))[:100]
    by_gene = sorted(joint, key=lambda i: (-joint[i], i))[:100]
    site = disease - {"cancer", "carcinoma", "tumor", "cell", "malignant"}
    attributes = {
        i: features(records[i], site or disease, gene, j) for j, i in enumerate(by_gene, 1)
    }
    return by_site, by_gene, attributes


class Model:
    """Nested Dirichlet smoothing. Fit counts on training judgments only."""

    def __init__(self):
        self.bins = defaultdict(lambda: [0, 0, 0])

    def add(self, key, grade):
        for end in range(len(key) + 1):
            self.bins[key[:end]][grade] += 1

    def predict(self, key):
        if () not in self.bins:
            raise ValueError("No training examples")
        probs = [1 / 3] * 3
        for end in range(len(key) + 1):
            mass = 3 if not end else 20
            counts = self.bins.get(key[:end], (0, 0, 0))
            probs = [
                (n + mass * p) / (sum(counts) + mass) for n, p in zip(counts, probs, strict=True)
            ]
        return probs


def fit(training, records):
    model = Model()
    for q in training:
        _, _, attributes = candidates(records, q)
        for i, key in attributes.items():
            model.add(key, q.labels[i])
    return model


def related(a, b):
    return bool(
        a.pmid in b.refs
        or b.pmid in a.refs
        or len(a.refs & b.refs) >= 2
        or a.registrations & b.registrations
    )


def gain(probs, best, observed=()):
    """Expected improvement of the best grade yet, before subtracting one reading cost."""
    counts = Counter(observed)
    return sum(
        max(0, u - best) * (4 * probs[g] + counts[g]) / (4 + len(observed))
        for g, u in enumerate(PAYOFF)
    )


def read(policy, ranked, priors, records, reveal, price, limit=5):
    """The only label access is reveal(i), called once after an action is taken."""
    available = list(ranked)
    opened = {}
    best = 0.0
    updates = 0
    while available and len(opened) < limit and best < 1:
        if policy in ("disease", "genes"):
            i = available[0]
        else:
            values = {}
            for candidate in available:
                observed = []
                if policy == "linked":
                    observed = [
                        g for j, g in opened.items() if related(records[candidate], records[j])
                    ]
                    updates += bool(observed)
                values[candidate] = gain(priors[candidate], best, observed)
            i = max(values, key=values.get)
            if values[i] <= price:
                break
        available.remove(i)
        opened[i] = reveal(i)
        best = max(best, PAYOFF[opened[i]])
    return {
        "net": best - len(opened) * price,
        "hit": int(best == 1),
        "reads": len(opened),
        "path": list(opened),
        "grades": list(opened.values()),
        "neighbor_updates": updates,
    }


def run_case(q, records, model, price):
    site, genes, attributes = candidates(records, q)
    priors = {i: model.predict(key) for i, key in attributes.items()}
    policies = {
        arm: read(
            arm, site if arm == "disease" else genes, priors, records, q.labels.__getitem__, price
        )
        for arm in POLICIES
    }
    return {
        "key": q.key,
        "site": q.disease,
        "gene": q.gene,
        "eligible": len(q.labels),
        "grade2": sum(y == 2 for y in q.labels.values()),
        "policies": policies,
    }


def summarize(rows):
    if not rows:
        raise ValueError("No cases")
    result = {}
    for arm in POLICIES:
        values = [r["policies"][arm] for r in rows]
        result[arm] = {
            "hits": sum(v["hit"] for v in values),
            "reads": sum(v["reads"] for v in values),
            "mean_reads": round(mean(v["reads"] for v in values), 4),
            "net": round(mean(v["net"] for v in values), 4),
            "neighbor_cases": sum(v["neighbor_updates"] > 0 for v in values),
        }
    return result


def uncertainty(rows, a, b, draws=5000):
    """Paired percentile interval, resampling disease names as clusters."""
    clusters = defaultdict(list)
    for row in rows:
        values = row["policies"]
        clusters[row["site"]].append(values[a]["net"] - values[b]["net"])
    random = Random(2718)
    groups = list(clusters.values())
    deltas = sorted(
        mean(v for g in random.choices(groups, k=len(groups)) for v in g) for _ in range(draws)
    )
    return [round(deltas[int(draws * q)], 4) for q in (0.025, 0.975)]


def run(folder):
    header, records = read_cache(folder / "judged.jsonl.gz")
    train, test, counts = cases(folder, records)
    model = fit(train, records)
    summary = {
        "snapshot": header["snapshot"],
        "counts": counts,
        "train": len(train),
        "test": len(test),
        "sites": len({q.disease for q in test}),
        "fit_rows": sum(model.bins[()]),
        "sensitivity": {},
    }
    for price in PRICES:
        rows = [run_case(q, records, model, price) for q in test]
        summary["sensitivity"][str(price)] = summarize(rows)
        if price == 0.05:
            summary["pairs"] = {
                f"{a}-{b}": uncertainty(rows, a, b)
                for a, b in [("genes", "disease"), ("value", "genes"), ("linked", "value")]
            }
            summary["cases"] = rows
    print(json.dumps({k: v for k, v in summary.items() if k != "cases"}))
    (folder / "replay.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
