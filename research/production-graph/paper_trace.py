"""Measure how often a supplier attribution is visible outside paper abstracts."""

import json
import re
import sys
from pathlib import Path

from treasury_inputs import HERE, file_digest

from data import marts

MANIFEST_SHA = "701701a398c63966176e7febc15edce9d902929471c3ab371ee17fdfc1305247"
ALIAS = r"\b(?:Jinan Jingzheng|nanoln)\b"
VENDOR = re.compile(ALIAS, re.I)
SOURCE = re.compile(
    r"\b(purchased|supplied|obtained|procured|acquired|bought|provided)\s+"
    r"(?:by|from)\s+(?:(?:the|company|a|vendor)\s+){0,3}" + ALIAS,
    re.I,
)
SPONSOR = re.compile(
    r"\b(?:DoD|DARPA|AFOSR|ONR|ARO|Department of Defense|Air Force Office of Scientific "
    r"Research|U\.?S\.? Army Research Office|Office of Naval Research|"
    r"Defense Advanced Research Projects Agency)\b"
)


def flags(title, abstract, text):
    text = text or ""
    attributed = SOURCE.findall(text)
    purchased = any(v.lower() in ("purchased", "bought") for v in attributed)
    sponsor = bool(SPONSOR.search(text))
    body = bool(VENDOR.search(text))
    metadata = bool(VENDOR.search(title or "") or VENDOR.search(abstract or ""))
    return {
        "body": body,
        "title_or_abstract": metadata,
        "body_only": body and not metadata,
        "attribution": bool(attributed),
        "attribution_and_token": bool(attributed and sponsor),
        "purchase": purchased,
        "purchase_and_token": purchased and sponsor,
    }


def physics(folder):
    # The verifier and its sibling scripts use top-level imports.
    original = sys.path[:]
    try:
        sys.path.insert(0, str(HERE.parents[1] / "data/arxiv"))
        from text_mirror import check_file, plan
    finally:
        sys.path[:] = original

    manifest = folder / "manifest.json"
    if file_digest(manifest) != MANIFEST_SHA:
        raise ValueError("Unexpected arXiv mirror")
    parts = {
        k: v
        for k, v in json.loads(manifest.read_bytes())["parts"].items()
        if k.startswith("physics/")
    }
    files = plan(folder, parts)
    for name, path in files.items():
        check_file(path, parts[name])
    return [str(p) for p in files.values()], sum(v["rows"] for v in parts.values())


def run(root):
    paths, expected = physics(root / "industry" / "markdown")
    with marts.connect() as db:
        db.read_parquet(paths).create_view("papers")
        n, ids = db.execute("SELECT count(*), count(DISTINCT arxiv_id) FROM papers").fetchone()
        if not n or n != expected or n != ids:
            raise ValueError("Missing or duplicated entries")
        # A liberal prefilter before applying the exact Python rules to each document.
        rows = db.execute("""
            SELECT arxiv_id, title, abstract, text FROM papers
            WHERE regexp_matches(text,'Jinan Jingzheng|NanoLN','i')
               OR regexp_matches(abstract,'Jinan Jingzheng|NanoLN','i')
               OR regexp_matches(title,'Jinan Jingzheng|NanoLN','i')
        """).fetchall()
    outcomes = {key: flags(t, a, s) for key, t, a, s in rows}
    if not outcomes:
        raise ValueError("No papers reached the filter")
    counts = {k: sum(outcome[k] for outcome in outcomes.values()) for k in flags("", "", "")}
    return {
        "files": len(paths),
        "papers": n,
        **counts,
        "reviewed": {i: outcomes[i] for i in ["1708.02889", "2107.01171", "2601.18043"]},
    }


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2))
