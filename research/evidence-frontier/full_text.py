"""When is a full-text lookup promising? Replay Evidence Inference 2.0 reviewer locations."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import tarfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from random import Random
from urllib.request import urlopen

from retrieval import tokens

URL = "https://evidence-inference.ebm-nlp.com/v2.0.tar.gz"
DIGEST = "6abe0d4ec0d331834981c0171c3c79d47515761867f82f1dc6066e43863a1586"
SPLITS = ("train", "validation", "test")
ARCHIVE = "v2.0.tar.gz"
PROMPTS = "prompts_merged.csv"
ANNOTATIONS = "annotations_merged.csv"


def load_source(folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ARCHIVE
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(URL, timeout=90) as response:
            data = response.read(38_000_000)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Inspect the changed Evidence Inference archive")
    if not path.exists():
        path.write_bytes(data)
    wanted = {PROMPTS, ANNOTATIONS, "README.md"} | {
        f"splits/{key}_article_ids.txt" for key in SPLITS
    }
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r|gz") as t:
        for member in t:
            if member.name in wanted and member.isfile():
                files[member.name] = t.extractfile(member).read().decode("utf-8-sig")
                if files.keys() == wanted:
                    break
    if files.keys() != wanted:
        raise ValueError("Incomplete input")
    return files


def prompts(files):
    return {int(row["PromptID"]): row for row in csv.DictReader(io.StringIO(files[PROMPTS]))}


def splits(files):
    result = {}
    for key in SPLITS:
        ids = set(files[f"splits/{key}_article_ids.txt"].splitlines())
        if not ids or result.keys() & ids:
            raise ValueError("Article split is empty or leaks")
        result.update(dict.fromkeys(ids, key))
    return result


def accepted(files, questions):
    end = files["README.md"].split("# Caveat:", 1)[1]
    excluded = set(map(int, re.findall(r"\d+", end)))
    if not excluded:
        raise ValueError("Review authors' exclusions")
    rows = defaultdict(list)
    counts = Counter()
    counts["all_prompts"] = len(questions)
    counts["flagged_prompts"] = len(excluded & questions.keys())
    for row in csv.DictReader(io.StringIO(files[ANNOTATIONS])):
        counts["all_annotations"] += 1
        ident = int(row["PromptID"])
        if row["PMCID"] != questions[ident]["PMCID"]:
            raise ValueError("Wrong article")
        if ident in excluded or row["Valid Label"] != "True" or row["Valid Reasoning"] != "True":
            continue
        if row["In Abstract"] not in ("True", "False"):
            raise ValueError("Unknown evidence location")
        counts["retained_annotations"] += 1
        rows[ident].append(row["In Abstract"] == "True")
    counts["retained_prompts"] = len(rows)
    counts["mixed_locations"] = sum(any(values) and not all(values) for values in rows.values())
    return rows, counts


def abstracts(folder):
    records = defaultdict(list)
    with gzip.open(folder / "sources.jsonl.gz", "rt") as f:
        header = json.loads(next(f))
        for line in f:
            code, _, abstract = json.loads(line)
            if code.startswith("PMC") and abstract and abstract.strip():
                records[code[3:]].append(abstract)
    return header, {key: set(tokens(v[0])) for key, v in records.items() if len(v) == 1}


def overlap(text, words):
    query = set(tokens(text))
    return len(words & query) / len(query) if query else 0.0


def bucket(value):
    return 0 if value == 0 else 1 if value < 0.5 else 2 if value < 1 else 3


@dataclass(frozen=True)
class Assignment:
    article: str
    tie: bytes
    fractions: tuple[float, ...]
    beyond: bool

    @property
    def features(self):
        return tuple(map(bucket, self.fractions))


def sample(files, words):
    questions = prompts(files)
    labels, counts = accepted(files, questions)
    assignment = splits(files)
    groups = defaultdict(list)
    for ident, locations in labels.items():
        row = questions[ident]
        code = row["PMCID"]
        if code not in assignment:
            counts["no_split"] += 1
            continue
        if code not in words:
            counts["no_abstract"] += 1
            continue
        features = tuple(
            overlap(row[k], words[code]) for k in ("Outcome", "Intervention", "Comparator")
        )
        tie = hashlib.sha256(f"choice-{ident}".encode()).digest()
        groups[assignment[code]].append(Assignment(code, tie, features, not any(locations)))
    if not all(groups[g] for g in SPLITS):
        raise ValueError("Missing split")
    return groups, counts


def estimate(training):
    """Use only input terms and the training split's evidence-location flags."""
    table = defaultdict(Counter)
    if not training:
        raise ValueError("Empty training set")
    for row in training:
        key = row.features
        for j in range(len(key) + 1):
            table[key[:j]][row.beyond] += 1

    def predict(row):
        key = row.features
        rate = 0.5
        for j in range(len(key) + 1):
            x = table.get(key[:j], Counter())
            mass = 20 if j else 2
            rate = (x[True] + mass * rate) / (x.total() + mass)
        return rate

    return predict


def allocation(test, predict):
    if not test:
        raise ValueError("Empty test set")
    positives = sum(r.beyond for r in test)
    total = len(test)
    output = {"prompts": total, "articles": len({r.article for r in test}), "beyond": positives}
    outcomes = sorted(test, key=lambda r: (r.fractions[0], r.tie))
    fitted = sorted(test, key=lambda r: (-predict(r), r.tie))
    for fraction in (10, 25, 50):
        k = total * fraction // 100
        if not k:
            raise ValueError("Empty review budget")
        output[str(fraction)] = {
            "open": k,
            "random_expectation": round(k * positives / total, 2),
            "low_overlap": sum(r.beyond for r in outcomes[:k]),
            "fitted": sum(r.beyond for r in fitted[:k]),
        }
    return output


def robustness(test, predict, draws=2000):
    """Descriptive paired percentiles, resampling complete test articles at 25% capacity."""
    articles = sorted({r.article for r in test})
    if len(articles) < 2 or draws < 40:
        raise ValueError("Need several articles and at least forty draws")
    low = sorted(test, key=lambda r: (r.fractions[0], r.tie))
    model = sorted(test, key=lambda r: (-predict(r), r.tie))
    rand = Random(20261217)
    values = defaultdict(list)

    def positives(order, k, weights):
        found = 0
        for row in order:
            used = min(k, weights[row.article])
            found += used * row.beyond
            k -= used
            if k == 0:
                return found
        raise ValueError("Budget exceeds the resampled pool")

    for _ in range(draws):
        counts = Counter(rand.choices(articles, k=len(articles)))
        n = sum(counts[r.article] for r in test)
        k = n // 4
        if not k:
            raise ValueError("Empty resampled budget")
        base = sum(counts[r.article] for r in test if r.beyond) / n
        simple = positives(low, k, counts) / k
        fitted = positives(model, k, counts) / k
        values["low_overlap_rate"].append(simple)
        values["low_minus_random"].append(simple - base)
        values["low_minus_fitted"].append(simple - fitted)
    return {
        key: [round(sorted(v)[int(p * draws)], 4) for p in (0.025, 0.975)]
        for key, v in values.items()
    }


def run(folder, prepare):
    files = load_source(folder)
    if prepare:
        ids = {int(r["PMCID"]) for r in prompts(files).values()}
        if not ids:
            raise ValueError("No prompts")
        (folder / "pmcs.json").write_text(json.dumps(sorted(ids)))
        print(len(ids), "unique PMC identifiers")
        return
    header, words = abstracts(folder)
    groups, counts = sample(files, words)
    predict = estimate(groups["train"])
    test = groups["test"]
    one = {}
    for row in sorted(test, key=lambda r: r.tie):
        one.setdefault(row.article, row)
    result = {
        "snapshot": header["snapshot"],
        "matched_abstracts": len(words),
        "counts": counts,
        "samples": {
            k: dict(
                prompts=len(v),
                articles=len({r.article for r in v}),
                beyond=sum(r.beyond for r in v),
            )
            for k, v in groups.items()
        },
        "test": allocation(test, predict),
        "article_bootstrap_25": robustness(test, predict),
        "one_per_article": allocation(list(one.values()), predict),
    }
    (folder / "allocation.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.prepare)
