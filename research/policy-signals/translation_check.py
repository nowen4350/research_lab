"""Recover short inputs from the archive, or audit previously saved local translations."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from policy_records import HERE, passage, read_records
from translate import prompt


def pinned(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Changed file {path.name}")
    return json.loads(raw)


def excerpt(text, start, end):
    # A page can render the same paragraph twice. Never pick between different texts.
    hits = {
        start + fragment[: fragment.index(end) + len(end)]
        for fragment in text.split(start)[1:]
        if end in fragment
    }
    if len(hits) != 1:
        raise ValueError(f"Expected a single passage beginning {start!r}")
    return hits.pop()


def inputs(root, plan):
    records = read_records()
    items = {}
    for key, spec in plan.items():
        lang = spec["lang"]
        source = records[key]["versions"][lang]
        path = root / "v1" / f"{key}.{lang}.{source['format']}"
        text = passage(path, source)
        if text is None:
            raise ValueError(f"Image-only source {key} needs transcription")
        items[key] = {"lang": lang, "text": excerpt(text, spec["start"], spec["end"])}
    if not items:
        raise ValueError("No translation inputs")
    return items


def validate(items, result):
    if not items or set(items) != set(result):
        raise ValueError("Missing or unexpected passages")
    for key, row in items.items():
        digest = hashlib.sha256(row["text"].encode()).hexdigest()
        if result[key]["input"] != digest or not result[key]["english"].strip():
            raise ValueError(f"Missing translation or mismatched input for {key}")


# Retrospective checks on these passages. Mark absent wording for review, not as ground truth.
MARKERS = {
    "cities": {
        "capacity": r"\bcomputing (?:power|capacity)\b",
        "question": r"\ball (?:the )?provinces\b.*\?",
    },
    "fujian": {
        "inclusive age": r"\bat least (one|1) year\b",
        "rack unit": r"\brack occupancy\b",
        "strict cutoff": r"\b(less than|below) 60\s*(%|per cent)",
        "presumption": r"\b(in principle|as a general rule)\b",
    },
    "state-council": {"compute and power": r"\bcomputing\b.*\belectricity\b"},
    "nuclear": {
        "fleet": r"\bnuclear fleet\b",
        "power and years": r"\b40 MW\b.*\b12[ -]year",
        "expected energy": r"\b(estimated|expected)\b.*\b230 GWh\b",
    },
    "grid": {
        "connected": r"\b(640 MW of connected|connected capacity of 640 MW)\b",
        "secured": r"\b(more than|over) 9 GW\b.*\bsecured\b.*\bconnections?\b",
    },
    "lfi": {"open research": r"\bopen research\b"},
}


def review(result):
    return {
        key: missing
        for key, checks in MARKERS.items()
        if (
            missing := [
                label
                for label, pattern in checks.items()
                if not re.search(pattern, result[key]["english"], re.IGNORECASE | re.DOTALL)
            ]
        )
    }


def changes(first, second):
    return sorted(k for k in first if first[k] != second[k])


def audit(root, plan, batch):
    terms = pinned(HERE / "terms.json", plan["terms"])
    altered = sorted(
        key for key, row in batch.items() if prompt(**row) != prompt(**row, terms=terms)
    )
    runs = {}
    for name, digest in plan["runs"].items():
        result = pinned(root / "mt" / (name + ".json"), digest)
        validate(batch, result)
        runs[name] = result
    if runs["repeat"] != runs["gpu"]:
        raise ValueError("The archived plain repeat should match")
    if changes(runs["gpu"], runs["gloss"]) != sorted([*altered, "pastef"]):
        raise ValueError("Recheck the extra change with prompt caching")
    if changes(runs["plain"], runs["terms"]) != altered:
        raise ValueError("Unexpected difference without prompt caching")
    print(f"Matched {len(batch)} inputs × {len(runs)} runs. Prompts changed {len(altered)}.")
    for name in ("cpu-clean", "plain", "terms"):
        print(name, json.dumps(review(runs[name]), sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="private directory containing policy-signals/")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--inputs", action="store_true", help="emit source snippets on stdout")
    mode.add_argument("--review", type=Path, help="compare a fresh batch to the same inputs")
    args = p.parse_args()
    root = args.root / "policy-signals"
    plan = json.loads((HERE / "translation-inputs.json").read_bytes())
    batch = inputs(root, plan["passages"])
    if args.inputs:
        print(json.dumps(batch, ensure_ascii=False, indent=2))
    elif args.review:
        result = json.loads(args.review.read_bytes())
        validate(batch, result)
        print(json.dumps(review(result), sort_keys=True))
    else:
        audit(root, plan, batch)


if __name__ == "__main__":
    main()
