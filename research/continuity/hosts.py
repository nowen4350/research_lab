"""Typed national resource relationships from the final Federal Register table."""

import re
from collections import defaultdict
from itertools import combinations

from mineral_review import norm
from pypdf import PdfReader


def fields(text):
    if text.startswith("No."):
        if text not in ("No.", "No. ."):
            raise ValueError("Check negative host statement")
        return []
    if text.startswith("Yes (for synthetic"):
        if not ("not for natural graphite" in text and "Needle coke" in text):
            raise ValueError("Graphite scope changed")
        return ["Needle coke"]
    if not text.startswith("Yes ") or not text.endswith("."):
        raise ValueError("Check host statement")
    # The sands parenthesis and residual category are each a single label.
    value = text.removeprefix("Yes ")[:-1]
    if "," not in value:
        value = value.replace(" and ", ", ")
    terms = re.split(r", (?![^()]*\))", value)
    if any(t.count("(") != t.count(")") or not t for t in terms):
        raise ValueError("Malformed host name")
    return sorted(t.capitalize() for t in terms)


def notes(pdf, ordered):
    source = PdfReader(pdf)
    text = ""
    for n in [2, 3]:
        portion = source.pages[n].extract_text().split("byproducts/co-products")[-1]
        text += " " + portion.split("VerDate")[0].split("The List of Critical Minerals is not")[0]
    trimmed = norm(re.sub(r"\.{2,}", " ", text)).replace("zir- conium", "zirconium")
    names = "|".join(map(re.escape, ordered))
    parts = re.split(rf"\b({names}) (?=Yes\b|No\.)", trimmed)
    if parts[1::2] != ordered:
        raise ValueError("Host mapping does not cover final list in order")
    return {name: fields(v.strip()) for name, v in zip(parts[1::2], parts[2::2], strict=True)}


def graph(rows):
    reverse = defaultdict(list)
    shared = defaultdict(list)
    for k, labels in rows.items():
        if len(set(labels)) != len(labels):
            raise ValueError("Duplicate host relationship")
        for h in labels:
            reverse[h].append(k)
    for host, names in reverse.items():
        for pair in combinations(sorted(names), 2):
            shared[pair].append(host)
    standard = {k: v for k, v in rows.items() if "Other rare earths" not in v}
    return {
        "byproduct": rows,
        "host": dict(reverse),
        "single_label": sorted(k for k, v in rows.items() if len(v) == 1),
        "summary": {
            "origins": len(reverse),
            "rows": len(rows),
            "positive": sum(map(bool, rows.values())),
            "links": sum(map(len, rows.values())),
            "pairs": len(shared),
            "pairs_without_family_rows": sum(a in standard and b in standard for a, b in shared),
        },
    }


def build(root, series):
    names = [r["name"] for r in series["screens"][:60]]
    edges = notes(root / "fr.pdf", names)
    only_synthetic = edges.pop("Graphite")
    edges.update({"Natural graphite": [], "Synthetic graphite": only_synthetic})
    return graph(edges)
