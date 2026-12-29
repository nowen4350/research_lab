"""Recover the public options from two captures, before attaching any later enactments."""

import base64
import gzip
import hashlib
import json
import re
from collections import Counter

from retaliation_data import CA, HERE, SEAL, SOURCES, digest, sha
from retaliation_inputs import LOCAL, check
from retaliation_lists import canada, schedules

ADDITIONS = HERE / "retaliation-addendum.json"
SHORTLIST = HERE / "retaliation-shortlist-lock.json"
METHODS = (
    "retaliation-shortlist.md",
    ADDITIONS.name,
    "retaliation_shortlist_plan.py",
    SEAL.name,
    "retaliation_lists.py",
    "retaliation_score.py",
    "retaliation_match.py",
    "retaliation_baskets.py",
    "retaliation_challenge.py",
)
CORE = {"72", "73", "76"}


def columns(text):
    """Check the first-cell extraction against an independent row-header scan."""
    rows = re.findall(r"<tr\b.*?>(.*?)</tr>", text, re.S)
    if not rows or "Tariff Item" not in rows[0]:
        raise ValueError("No tariff item header")
    ids = []
    for row in rows[1:]:
        first = re.split(r"</t[hd]>", row)[0]
        parts = re.findall(r"\d{4}\.\d{2}\.\d{2}", first)
        if len(parts) != 1:
            raise ValueError("Ambiguous tariff item")
        ids.append(parts[0])
    headers = re.findall(r'<th scope="row" class="fnt-nrml">\s*(\d{4}\.\d\d\.\d\d)', text)
    if ids != headers or not ids or len(ids) != len(set(ids)):
        raise ValueError("Scope mismatch or repeated item")
    return {s.replace(".", "") for s in ids}


def capture(data, when, index, url):
    # The Internet Archive CDX digest describes the original gzip member.
    if (
        index[1:5] != [when, url, "text/html", "200"]
        or base64.b32encode(hashlib.sha1(data, usedforsecurity=False).digest()).decode() != index[5]
    ):
        raise ValueError("Archive identity")
    page = gzip.decompress(data).decode("utf-8")
    words = " ".join(page.split()).lower()
    if not (
        'name="dcterms.issued" title="w3cdtf" content="2025-03-04"' in words
        and "imposition of tariffs on goods listed in table 1 prior to the end" in words
    ):
        raise ValueError("Proposal or timing changed")
    return columns(page)


def recover(root):
    folder = root / LOCAL
    docs = json.loads(ADDITIONS.read_bytes())["documents"]
    check(folder, list(docs), docs)
    check(
        folder,
        [
            "canada.html",
            "canada-feb.html",
            "canada-order.html",
            "canada-order-feb.html",
            "schedule.pdf",
            "canada-schedule.pdf",
        ],
        json.loads(SOURCES.read_bytes())["documents"],
    )
    earlier = canada(folder)
    tariff = schedules(folder)[CA]
    catalog = json.loads((folder / "ca-cdx.json").read_bytes())[1:]
    groups = []
    for t, entry in zip(("20250305001416", "20250306123009"), catalog, strict=True):
        f = folder / f"ca-draft{t[6:8]}.html.gz"
        groups.append(capture(f.read_bytes(), t, entry, docs["ca-proposal.html"]["url"]))
    first, second = groups
    if first != second or len(first) != 4416 or len({k[:6] for k in first}) != 3442:
        raise ValueError("Different proposals")
    return tariff, earlier, first


def candidates(tariff, earlier, draft):
    excluded = {k[:6] for k in earlier}
    lines = Counter(k[:6] for k in tariff)
    offered = Counter(k[:6] for k in draft & tariff if k[:6] not in excluded)
    if not offered or not earlier <= tariff:
        raise ValueError("No supported candidates")
    return {k: n == lines[k] for k, n in sorted(offered.items())}


def stamp(root, records):
    tariff, earlier, draft = recover(root)
    groups = candidates(tariff, earlier, draft)
    dated = {}
    for year in ("2023", "2022"):
        rows = [
            r
            for r in records[year]["predictions"][str(CA)]
            if r["kind"] == "made" and "scores" in r and r["hs"] in groups
        ]
        dated[year] = {
            "eligible": len(rows),
            "scores": sum(len(r["scores"]) for r in rows),
            "non_core": sum(r["chapter"] not in CORE for r in rows),
            "sha256": digest(rows),
        }
    result = {
        "methods": {k: sha(HERE / k) for k in METHODS},
        "proposed_items": len(draft),
        "in_schedule": len(draft & tariff),
        "overlap_first_order": len(earlier & draft),
        "eligible_groups": len(groups),
        "whole_groups": sum(groups.values()),
        "table_sha256": digest(sorted(draft)),
        "options_sha256": digest(groups),
        "predictions": dated,
    }
    return result, (tariff, earlier, draft)


def verify_shortlist(root, records):
    result, inputs = stamp(root, records)
    if result != json.loads(SHORTLIST.read_bytes()):
        raise ValueError("Shortlist or predictions changed")
    return inputs
