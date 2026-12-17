"""Can context and citation links find a known report? No patient records are used."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from heapq import nlargest
from pathlib import Path
from statistics import mean

from corpus import combined, neighbors, registry_links

HERE = Path(__file__).parent
STOP = frozenset(
    [
        "a",
        "an",
        "of",
        "on",
        "in",
        "the",
        "for",
        "versus",
        "or",
        "with",
        "by",
        "and",
        "to",
        "is",
        "was",
        "are",
        "do",
        "does",
        "at",
        "after",
        "what",
        "as",
        "how",
        "has",
        "from",
        "this",
        "that",
        "be",
        "can",
        "when",
        "between",
        "which",
        "if",
        "compared",
        "who",
        "it",
        "i",
        "no",
        "study",
        "trial",
        "patients",
        "than",
        "group",
        "women",
        "effect",
        "using",
        "there",
        "were",
        "did",
        "more",
    ]
)
WORD = re.compile(r"[a-z0-9]+")
EXCLUDE = {"Retracted Publication", "Retraction of Publication", "Published Erratum"}
CONCEPTS = {
    "dense": r"\bdense\b|breast density",
    "normal mammogram": r"(?:negative|normal|benign|unremarkable) (?:screening )?mammogra",
    "MRI": r"\bmri\b|magnetic resonance",
    "short MRI": r"abbreviated|fast mri",
    "ultrasound": r"ultraso(?:und|no)|sonograph",
    "contrast mammography": r"contrast[- ]enhanced (?:digital )?mammogra|\bcem\b",
    "tomosynthesis": r"tomosynth|\bdbt\b",
    "AI": r"artificial intelligence|\bai\b|deep learning",
    "double read": r"double[- ]read",
    "repeat round": (
        r"second (?:mri |screening |supplemental )*round"
        r"|subsequent round|second screen"
    ),
    "family": r"familial|family history|first[- ]degree relative",
    "40s": r"(?:40|forty)\s*(?:-|–|to)\s*49",
    "resected": r"resect(?:ed|ion)|adjuvant",
    "advanced disease": r"advanced|metastatic|unresectable",
    "prior therapy": r"previously treated|prior (?:treatment|therapy)|refractory|second.line",
    "initial therapy": r"first.line|untreated|treatment.na[iï]ve",
    "IDH1": r"idh[- ]?1\b",
    "FGFR2": r"fgfr[- ]?2\b",
    "crossover": r"cross[- ]?over",
    "endoscopic": r"endoscop",
    "community": r"community|cluster[- ]random|village",
}
ENDPOINTS = {
    "interval": r"interval[- ](?:breast )?cancers?",
    "false_positive": r"false[- ]positive",
    "detection": r"detection|detected|detect ",
    "advanced": r"advanced (?:stage )?(?:breast )?cancer|stage (?:ii|2)",
    "stage": r"stage|node[- ]positive|nodal",
    "workload": r"workload|reading (?:time|volume)|reading burden",
    "accuracy": r"sensitivity|specificity",
    "survival": r"overall survival|survival rate|\bos\b",
    "progression": r"progression[- ]free survival|\bpfs\b",
    "response": r"objective response|objective (?:tumou?r )?response|\borr\b",
    "incidence": r"incidence|incident gastric|developed gastric|occurrence of gastric",
    "metachronous": r"metachronous",
    "mortality": r"mortality|deaths?",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in (CONCEPTS | ENDPOINTS).items()}
ARMS = ("titles", "citations", "context")


@dataclass(frozen=True)
class Question:
    key: str
    topic: str
    query: str
    endpoint: str
    targets: tuple[int, ...]


def examples():
    return [
        Question(*row[:4], tuple(row[4]))
        for row in json.loads((HERE / "questions.json").read_text())
    ]


def registry_questions(registry, examples, *, mentions=None, include_derived=False):
    """Use result links as imperfect labels. Never put linked PMIDs into the index by fiat."""
    exclude = {pmid for q in examples for pmid in q.targets}
    seen = set()
    for topic, trials in sorted(registry.items()):
        for nct, row in sorted(trials.items()):
            refs = list(registry_links(row))
            targets = tuple(
                sorted(
                    {
                        i
                        for i, kind in refs
                        if (kind == "RESULT" or include_derived)
                        and (mentions is None or (nct, i) in mentions)
                    }
                )
            )
            if not targets or nct in seen or any(i in exclude for i, _ in refs):
                continue
            section = row["protocolSection"]
            desc = section["identificationModule"]
            outcomes = section.get("outcomesModule", {}).get("primaryOutcomes", [])
            measure = " ".join(x["measure"] for x in outcomes)
            query = f"{desc['briefTitle']} {measure}"
            if acronym := desc.get("acronym"):
                query = re.sub(re.escape(acronym), " ", query, flags=re.I)
            query = re.sub(r"\bNCT\s?\d{8}\b", "", query, flags=re.I)
            endpoint = next((tag for tag in ENDPOINTS if PATTERNS[tag].search(measure)), "")
            seen.add(nct)
            yield Question(nct, topic, query, endpoint, targets)


def tokens(text):
    return [t for t in WORD.findall(text.lower()) if t not in STOP and len(t) > 1]


def index(records, ids, vocabulary):
    """One BM25 collection per subject, with identical document frequencies in all arms."""
    lengths = {}
    postings = defaultdict(list)
    for i in sorted(ids):
        paper = records[i]
        if EXCLUDE.intersection(paper.types):
            continue
        words = tokens(paper.text)
        lengths[i] = len(words)
        for word, tf in Counter(w for w in words if w in vocabulary).items():
            postings[word].append((i, tf))
    if not lengths or not sum(lengths.values()):
        raise ValueError("No searchable records")
    avg = mean(lengths.values())
    for word, hits in postings.items():
        idf = math.log(1 + (len(lengths) - len(hits) + 0.5) / (len(hits) + 0.5))
        postings[word] = [
            (i, idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * lengths[i] / avg))) for i, tf in hits
        ]
    return postings


def lexical(postings, query):
    scores = Counter()
    for term in sorted(set(tokens(query))):
        for i, weight in postings.get(term, ()):
            scores[i] += weight
    return scores


def context_score(paper, lexical_fraction, concepts, endpoint):
    """Soft prompts for a human reader. Matching words cannot establish eligibility."""
    text = paper.text
    matches = [name for name in concepts if PATTERNS[name].search(text)]
    coverage = len(matches) / len(concepts) if concepts else 0.0
    outcome = 0.0
    if endpoint and PATTERNS[endpoint].search(text):
        outcome = 1.0 if PATTERNS[endpoint].search(paper.title) else 0.65
    design = float(paper.rct or "Clinical Trial" in paper.types)
    score = 0.60 * lexical_fraction + 0.22 * coverage + 0.12 * outcome + 0.06 * design
    return score, matches, bool(outcome)


def rank(records, seeds, postings, question):
    scores = lexical(postings, question.query)
    candidates = nlargest(100, scores, key=lambda i: (scores[i], -i))
    initial = nlargest(100, (i for i in scores if i in seeds), key=lambda i: (scores[i], -i))
    maximum = max(scores.values(), default=1)
    concepts = [name for name in CONCEPTS if PATTERNS[name].search(question.query)]
    context = {
        i: context_score(records[i], scores[i] / maximum, concepts, question.endpoint)
        for i in candidates
    }
    ranked = sorted(candidates, key=lambda i: (-context[i][0], -scores[i], i))
    orders = dict(titles=initial, citations=candidates, context=ranked)
    ranks = {
        name: next((j for j, i in enumerate(order, 1) if i in question.targets), None)
        for name, order in orders.items()
    }
    return {
        "key": question.key,
        "topic": question.topic,
        "ranks": ranks,
        "ids": {name: order[:10] for name, order in orders.items()},
        "concepts": concepts,
        "endpoint": question.endpoint,
        "prompts": {
            i: {
                "matched": context[i][1],
                "outcome": context[i][2],
                "trial_ids": sorted(records[i].registrations),
            }
            for i in ranked[:10]
        },
    }


def metrics(rows):
    if not rows:
        raise ValueError("No evaluation questions")
    result = {}
    for arm in ARMS:
        ranks = [row["ranks"][arm] or math.inf for row in rows]
        result[arm] = {f"top{k}": sum(r <= k for r in ranks) for k in (1, 5, 10, 100)}
        result[arm]["mrr100"] = round(mean(1 / r for r in ranks), 4)
    return result


def evaluate(records, registry, questions):
    links, _ = neighbors(records, registry)
    rows = []
    for topic in sorted({q.topic for q in questions}):
        cases = [q for q in questions if q.topic == topic]
        seeds = {i for i, p in records.items() if topic in p.topics}
        pool = seeds | (links[topic] & records.keys())
        vocab = {w for q in cases for w in tokens(q.query)}
        postings = index(records, pool, vocab)
        for q in cases:
            result = rank(records, seeds, postings, q)
            result["reachable"] = [bool(set(q.targets) & group) for group in (seeds, pool)]
            result["targets"] = list(q.targets)
            rows.append(result)
    return rows


def main(folder):
    header, records, registry = combined(folder)
    panel = examples()
    extra = list(registry_questions(registry["studies"], panel))
    rows = evaluate(records, registry["studies"], panel + extra)
    if not panel or not extra:
        raise ValueError("Need both sets")
    for label, is_external in [("panel", False), ("registry", True)]:
        sample = [r for r in rows if r["key"].startswith("NCT") == is_external]
        print(label, len(sample), [sum(r["reachable"][j] for r in sample) for j in [0, 1]])
        print(metrics(sample))
    result = {"snapshot": header["snapshot"], "version": registry["version"], "rows": rows}
    (folder / "retrieval.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
