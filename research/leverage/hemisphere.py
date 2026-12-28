"""Recheck the four agreement texts selected by CRS R48960, footnotes 40–41."""

import argparse
import logging
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, normalized, read

LEDGER = Path(__file__).with_name("hemisphere-inputs.json")
PHRASES = (
    "undersea cables",
    "digital logistics platforms",
    "on identifying suppliers",
    "consult on standards and security specifications",
)
PAGES = {
    "argentina.pdf": (35, None, None, None),
    "ecuador.pdf": (None, None, None, None),
    "guatemala.pdf": (166, 166, 166, None),
    "salvador.pdf": (158, 158, None, 158),
}


def check(root):
    meta = read(LEDGER)
    documents = meta["documents"]
    if set(documents) != {*PAGES, "report.html"}:
        raise ValueError("Changed document set")
    count = 0
    hits = [0] * len(PHRASES)
    for name, r in documents.items():
        if not r["checks"] or len(r["sha256"]) != 64:
            raise ValueError(name)
        if root is not None:
            path = archived(root / meta["version"], Path(name).stem, r)
            anchors(path, r)
        if name not in PAGES:
            continue
        expected = PAGES[name]
        for j, page in enumerate(expected):
            hits[j] += int(page is not None)
            if page and not any(
                x["page"] == page and PHRASES[j] in normalized(x["text"]) for x in r["checks"]
            ):
                raise ValueError(f"No matching passage for {name} {PHRASES[j]}")
        if root is None:
            continue
        found = [set() for _ in PHRASES]
        for i, p in enumerate(PdfReader(path).pages, 1):
            s = normalized(p.extract_text())
            count += 1
            for j, phrase in enumerate(PHRASES):
                if phrase in s:
                    found[j].add(i)
        if found != [{p} if p else set() for p in expected]:
            raise ValueError(f"Check phrasing for {name} {found}")
    if not all(hits) or (root and count == 0):
        raise ValueError("Empty comparison")
    return count, hits


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    pages, counts = check(args.root)
    print(
        "Four agreement texts,",
        f"{pages} pages scanned" if pages else "saved passage ledger",
        counts,
    )
