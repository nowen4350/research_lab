"""Resolve archived references, then verify the seven PDF copies offline."""

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = Path("/srv/data/research-lab/repo/.local/releases/sha256")
NAMES = {"phase-one.pdf", "maggi-staiger.pdf", "liu-wen.pdf"}
REUSED = {"fearon.pdf", "powell.pdf", "jan.pdf", "max2022.pdf"}


def sources(ledger):
    if set(ledger["documents"]) != NAMES or set(ledger["reuse"]) != REUSED:
        raise ValueError("Incomplete source inventory")
    entries = ledger["documents"].copy()
    for name, item in ledger["reuse"].items():
        prior = json.loads((ROOT / item["manifest"]).read_text())["documents"][name]
        entries[name] = {**prior, "checks": item["checks"]}
    for name, row in entries.items():
        if not re.fullmatch("[a-f0-9]{64}", row["sha256"]) or not row["url"].startswith("https://"):
            raise ValueError(f"Missing source identity for {name}")
        if not row["checks"] or any(n < 1 or not text.strip() for n, text in row["checks"]):
            raise ValueError(f"Missing passages for {name}")
    return entries


def read_ledger():
    return json.loads((HERE / "shifting-evidence.json").read_text())


def verify(path, row):
    from pypdf import PdfReader

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if path.stat().st_size != row["bytes"] or digest != row["sha256"]:
        raise ValueError(f"Changed bytes in {path.name}")
    pages = {}
    with PdfReader(path) as pdf:
        for n, snippet in row["checks"]:
            if n not in pages:
                raw = pdf.pages[n - 1].extract_text()
                pages[n] = " ".join(unicodedata.normalize("NFKC", raw).casefold().split())
            if snippet not in pages[n]:
                raise ValueError(f"Missing passage on page {n} of {path.name}")
    return len(row["checks"])


def replay(root, archive):
    ledger = read_ledger()
    docs = sources(ledger)
    count = 0
    for name, row in docs.items():
        path = root / ledger["version"] / name
        if not path.is_file():
            path = archive / row["sha256"]
        count += verify(path, row)
    print(f"Matched {len(docs)} digests and {count} passages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    replay(args.root, args.archive)
