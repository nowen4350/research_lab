"""Verify pinned source files and selected readings offline, then replay both orders."""

import argparse
import hashlib
import json
import re
import unicodedata
from html import unescape
from pathlib import Path

from pypdf import PdfReader
from solar_battery import ADV, MANIFEST, check


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def html_body(path):
    html = path.read_text(encoding="utf-8")
    body = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", html)
    return unescape(re.sub(r"(?s)<[^>]+>", " ", body))


def verify_file(path, meta):
    if path.stat().st_size != meta["bytes"]:
        raise ValueError(f"Size changed: {path}")
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != meta["sha256"]:
            raise ValueError(f"Digest changed: {path}")

    reader = PdfReader(path) if path.suffix == ".pdf" else None
    checked = 0
    facts = meta.get("facts", {})
    for page, probes in meta["probes"].items():
        if bool(reader) != (int(page) > 0) or not probes:
            raise ValueError(f"Check the page reference for {path}:{page}")
        text = normalized(reader.pages[int(page) - 1].extract_text() if reader else html_body(path))
        for pattern in probes:
            token = normalized(pattern.format(**facts))
            if not token or token not in text:
                raise ValueError(f"Missing passage in {path.name} on page {page}: {token}")
            checked += 1
    if not checked:
        raise ValueError(f"No probes for {path}")
    return checked


def replay(root):
    files = json.loads(MANIFEST.read_text())["files"]
    if not files:
        raise ValueError("No sources")
    prior = json.loads((ADV / "files.json").read_text())["documents"]
    for current, earlier in [("china.pdf", "china25.pdf"), ("trends.pdf", "iea26.pdf")]:
        if files[current]["sha256"] != prior[earlier]["sha256"]:
            raise ValueError(f"Different vintage from the earlier solar study: {current}")
    count = sum(verify_file(root / name, item) for name, item in files.items())
    print(f"Verified {len(files)} files, {count} passages and 2 reused digests.")
    check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="directory containing the raw files")
    replay(parser.parse_args().root)
