"""Pinned, public Markdown source. No Hugging Face login, code execution or Arrow cache."""

import hashlib
import http.client
import io
import json
import re
import time
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REPO = "ragarwal/arxiv-markdown"
REVISION = "64afbfa92b18789ab91e5f6cb84543202187d49a"
TREE = "d3bf5717c857bb057a240c97ee50f757e5f27f68c5260935242bb44396a9d27c"
PARTS = 869
SIZE = 29_727_416_547
PAPERS = 1_730_536
HEADERS = {
    "User-Agent": "ResearchLab/1.0 (private scholarly search)",
    "Accept-Encoding": "identity",
}
ROOT = "https://huggingface.co"
LISTING = f"{ROOT}/api/datasets/{REPO}/tree/{REVISION}?recursive=true&limit=1000"


@dataclass(frozen=True)
class Part:
    name: str
    size: int
    sha256: str

    def __post_init__(self):
        if (
            not re.fullmatch(r"[a-z-]+/[0-9]{4}/part-[0-9]{4}[.]parquet", self.name)
            or not re.fullmatch("[0-9a-f]{64}", self.sha256)
            or not 0 < self.size <= 128 * 1024**2
        ):
            raise ValueError("Unexpected Markdown source file")

    @property
    def url(self):
        return f"{ROOT}/datasets/{REPO}/resolve/{REVISION}/{self.name}"


def validate(parts):
    inventory = {p.name: [p.size, p.sha256] for p in parts}
    encoded = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    if (
        len(parts) != PARTS
        or len(inventory) != PARTS
        or sum(p.size for p in parts) != SIZE
        or hashlib.sha256(encoded).hexdigest() != TREE
    ):
        raise ValueError("The file listing differs from the pinned Markdown release")
    return sorted(parts, key=lambda p: p.name)


def listing(open_url=urlopen):
    data = []
    page = LISTING
    visited = set()
    while page:
        if (
            page in visited
            or len(visited) >= 10
            or not page.startswith(LISTING.split("?")[0] + "?")
        ):
            raise ValueError("Unexpected Hugging Face pagination")
        visited.add(page)
        with open_url(Request(page, headers=HEADERS), timeout=45) as r:
            data.extend(json.loads(r.read(2_000_000)))
            link = re.search(r'<([^>]+)>; rel="next"', r.headers.get("Link", ""))
            page = link.group(1) if link else None
    return validate(
        [
            Part(row["path"], row["size"], row["lfs"]["oid"])
            for row in data
            if row["type"] == "file" and row["path"].endswith(".parquet")
        ]
    )


def fetch(part, open_url=urlopen, pause=time.sleep):
    """One bounded buffer per worker, retaining progress on interrupted transfers."""
    buffer = io.BytesIO()
    for attempt in range(6):
        offset = buffer.tell()
        req = Request(part.url, headers={**HEADERS, "Range": f"bytes={offset}-"})
        try:
            with open_url(req, timeout=90) as r:
                if r.status == 206:
                    if (
                        r.headers.get("Content-Range")
                        != f"bytes {offset}-{part.size - 1}/{part.size}"
                    ):
                        raise ValueError("Unexpected byte range from the source")
                elif offset or r.status != 200:
                    raise ValueError("Source did not honor the requested offset")
                while chunk := r.read(min(1024**2, part.size + 1 - buffer.tell())):
                    buffer.write(chunk)
                    if buffer.tell() > part.size:
                        raise ValueError("Source exceeded its pinned size")
            if buffer.tell() == part.size:
                break
            raise ConnectionError("Short source response")
        except (OSError, http.client.HTTPException) as exc:
            if attempt == 5 or (isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429):
                raise
            if buffer.tell() == part.size:
                break
            pause(2 ** (attempt + 1))
    if hashlib.sha256(buffer.getbuffer()).hexdigest() != part.sha256:
        raise ValueError(f"Source checksum mismatch for {part.name}")
    buffer.seek(0)
    return buffer
