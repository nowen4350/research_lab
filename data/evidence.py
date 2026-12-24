"""Verify archived documents and locate short, reviewed passages offline."""

import hashlib
import json
import unicodedata
from html.parser import HTMLParser

from pypdf import PdfReader

FORMATS = {
    "html": "html",
    "source": "html",
    "excerpt": "txt",
    "pdf": "pdf",
    "json": "json",
    "jpg": "jpg",
}


def read(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"Duplicate JSON key in {path.name}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


class Text(HTMLParser):
    """Exclude invisible source from issuer-page checks."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"style", "script", "noscript", "svg"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"style", "script", "noscript", "svg"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def normalized(text, compact=False):
    # Chinese pages often put a numeric token and its unit in separate spans.
    sep = "" if compact else " "
    return sep.join(unicodedata.normalize("NFKC", text).casefold().split())


def html_text(path):
    parser = Text()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return " ".join(parser.parts)


def archived(root, key, record):
    path = root / f"{key}.{FORMATS[record['format']]}"
    with path.open("rb") as f:
        if (
            path.stat().st_size != record["bytes"]
            or hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]
        ):
            raise ValueError(f"Changed input {path.name}")
    return path


def anchors(path, record, *, compact=False):
    """Check text on the indicated PDF page or the digest of its embedded scan."""
    if not record["checks"]:
        raise ValueError(f"No anchors for {path.name}")
    if record["format"] == "pdf":
        pages = PdfReader(path).pages
    else:
        raw = html_text(path) if record["format"] == "html" else path.read_text(encoding="utf-8")
        value = normalized(raw, compact)

    for marker in record["checks"]:
        if record["format"] == "pdf":
            if not 1 <= marker["page"] <= len(pages):
                raise ValueError(f"Invalid page in {path.name}")
            page = pages[marker["page"] - 1]
            if "image_sha256" in marker:
                images = page["/Resources"]["/XObject"]
                if len(images) != 1:
                    raise ValueError(f"Expected one page image in {path.name}")
                scan = images[next(iter(images))]
                if (
                    scan["/Subtype"] != "/Image"
                    or hashlib.sha256(scan.get_data()).hexdigest() != marker["image_sha256"]
                ):
                    raise ValueError(f"Changed scan in {path.name}")
                continue
            value = normalized(page.extract_text(), compact)
        match = normalized(marker["text"], compact)
        if not match or match not in value:
            raise ValueError(f"Check {path.name} at {marker}")
