"""Seal a second-window test of observed provider load as a capacity constraint."""

import json
import sys
from collections import Counter
from pathlib import Path

from host_activity import CODE, PRED, load_pages
from host_plan import DIR, digest, sha
from host_quotes import batch

from data.evidence import read

PLAN = DIR / "transfer-plan.md"
SEAL = DIR / "transfer-lock.json"


def table(items, pages):
    d = {}
    for x in items:
        for z in x.quotes:
            a = pages[x.slug][1].get(z.key)
            if a and a.requests is not None:
                d[x.slug, z.name, z.tag] = a.requests
    return d


def group(t):
    out = Counter()
    for (_, name, _), n in t.items():
        out[name] += n
    return out


def seal(root):
    items, _ = batch(root, "a")
    first = read(PRED)
    if first["pages"] != sha(root / "pages-a.json") or first["model"] != sha(CODE):
        raise ValueError("Page evidence changed")
    pages, _ = load_pages(root, "a", items)
    counts = table(items, pages)
    by_provider = group(counts)
    choices = [[k, v, 2 * v] for k, v in sorted(by_provider.items())]
    return {
        "plan": sha(PLAN),
        "code": sha(Path(__file__)),
        "first": sha(PRED),
        "offers": len(counts),
        "providers": len(choices),
        "total": sum(counts.values()),
        "digest": digest([sorted(counts.items()), choices]),
        "calls": 3,
    }


if __name__ == "__main__":
    print(json.dumps(seal(Path(sys.argv[1]) / "open-capital/work"), indent=2))
