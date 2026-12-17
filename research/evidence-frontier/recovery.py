"""Post-hoc terminology check. Candidate expansion does not resolve a clinical variant."""

import argparse
import json
import re
from pathlib import Path

from corpus import read_cache
from replay import cases
from retrieval import index, lexical, tokens

ANATOMY = re.compile(
    r"cholangiocarcinom|(?:bile[- ]duct|biliary[- ]tract)(?:s)?[- ]"
    r"(?:adeno)?(?:carcinom|cancer|neoplasm|malignan)",
    re.I,
)


def cues(paper, gene, variant):
    words = set(tokens(paper.text))
    digits = re.search(r"\d{3,}", variant)
    position = bool(digits and re.search(rf"(?<!\d){digits[0]}(?!\d)", paper.text))
    return (
        gene in words,
        bool(ANATOMY.search(paper.text)),
        bool(variant and variant in words),
        position,
    )


def compare(records, q):
    if q.disease != "cholangiocarcinoma":
        raise ValueError("This terminology check is scoped to cholangiocarcinoma")
    ids = set(q.labels)
    query = f"{q.disease} {q.gene}"
    index_data = index(records, ids, set(tokens(query)))
    scores = lexical(index_data, query)
    original = sorted(scores, key=lambda i: (-scores[i], i))
    gene, *other = tokens(q.gene)
    variant = other[0] if other else ""
    flags = {i: cues(records[i], gene, variant) for i in original}
    revised = sorted(original, key=lambda i: tuple(-int(f) for f in flags[i]) + (-scores[i], i))

    def first(order):
        return next((j for j, i in enumerate(order, 1) if q.labels[i] == 2), None)

    return {
        "case": q.key,
        "gene": q.gene,
        "pool": len(ids),
        "highest_grade": sum(x == 2 for x in q.labels.values()),
        "initial_rank": first(original),
        "revised_rank": first(revised),
        "initial_first": original[0],
        "revised_first": revised[0],
        "first_cues": flags[revised[0]],
    }


def main(folder):
    _, records = read_cache(folder / "judged.jsonl.gz")
    training, testing, _ = cases(folder, records)
    result = [compare(records, q) for q in training + testing if q.disease == "cholangiocarcinoma"]
    if len(result) != 5:
        raise ValueError("Inspect coverage before interpreting")
    (folder / "recovery.json").write_text(json.dumps(result, indent=2) + "\n")
    for row in result:
        print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
