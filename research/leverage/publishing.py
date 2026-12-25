"""Replay the precommitted breadth test, then check all positive 2026 listing texts."""

import json
import re
from collections import Counter

import roster
from terms_test import body

PERMISSIVE = {"mit", "apache-2.0"}


def evidence(row, root, links, reference):
    candidates = [r["rfilename"] for r in row["siblings"] if "licen" in r["rfilename"].casefold()]
    if len(candidates) > 1 or not re.fullmatch("[0-9a-f]{40}", row["sha"]):
        raise ValueError("Check files at this revision")
    name = candidates[0] if candidates else "README.md"
    url = f"https://huggingface.co/{row['id']}/raw/{row['sha']}/{name}"
    key = links[url]
    text = (root / key).read_text(encoding="utf-8-sig")
    (tag,) = [t[8:] for t in row["tags"] if t.startswith("license:")]
    if not candidates:
        # Only check a scalar front-matter field. Never promote a card to a license.
        header = text.split("---", 2)
        if (
            len(header) != 3
            or header[0].strip()
            or not re.search(rf"(?mi)^license:\s*{re.escape(tag)}\s*$", header[1])
        ):
            raise ValueError("Review card tag")
        return key, "card"
    if tag in PERMISSIVE:
        if body(tag, text) != reference[tag]:
            raise ValueError(f"Different license text for {key}")
        return key, tag
    if tag != "other":
        raise ValueError("Review comparison class")
    return key, "other"


def collect(root, files):
    """Verify all 119 positive records. Examples identify texts, not legal rights."""
    links = {v["url"]: k for k, v in files.items()}
    reference = {
        tag: body(tag, (root / k).read_text())
        for tag, k in [("mit", "mit-reference"), ("apache-2.0", "apache-reference")]
    }
    summary = {}
    counts = {}
    samples = {}
    for a in roster.KNOWN + roster.OTHER:
        key = f"list-{a}.json"
        if files[key]["url"] != roster.urls()[key]:
            raise ValueError("Wrong account response")
        rows = json.loads((root / key).read_bytes())
        summary[a] = roster.count(a, rows)
        if not summary[a]["complete_response"]:
            raise ValueError("Recheck coverage before interpreting absence")
        texts = Counter()
        examples = {}
        for r in sorted(rows, key=lambda r: r["id"]):
            entry = roster.inspect(r)
            if not entry or not entry["passes"] or not r["createdAt"].startswith("2026-"):
                continue
            if not r["createdAt"].endswith("Z"):
                raise ValueError("Missing UTC date")
            source, category = evidence(r, root, links, reference)
            texts[category] += 1
            if category not in examples:
                examples[category] = source
        counts[a] = dict(texts)
        samples[a] = examples
    result = {
        "accounts": summary,
        "verdict": roster.decision(summary),
        "texts": counts,
        "examples": samples,
    }
    check(result, files)
    return result


def check(result, files):
    accounts = result["accounts"]
    if result["verdict"] != roster.decision(accounts):
        raise ValueError("Wrong breadth verdict")
    total = Counter()
    for a, terms in result["texts"].items():
        examples = result["examples"][a]
        if set(terms) != set(examples) or not set(terms) <= PERMISSIVE | {"card", "other"}:
            raise ValueError("Missing example")
        for key in examples.values():
            if not files[key]["url"].startswith(f"https://huggingface.co/{a}/"):
                raise ValueError("Misassigned text")
        row = accounts[a]["2026"]
        if (
            sum(terms.values()) != row["passes"]
            or row["tagged"] + terms.get("other", 0) != row["passes"]
        ):
            raise ValueError("Inconsistent counts")
        total.update(terms)
    if (
        set(accounts) != set(result["texts"])
        or set(accounts) != set(result["examples"])
        or not total
    ):
        raise ValueError("Empty or incomplete audit")
    return dict(sorted(total.items()))
