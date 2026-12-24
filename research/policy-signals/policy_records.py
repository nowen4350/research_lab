"""Audit one record per proposition and keep each language edition attached."""

import argparse
import calendar
import hashlib
import json
import re
import unicodedata
import zipfile
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from pypdf import PdfReader

HERE = Path(__file__).parent


def latest(value):
    """Conservative endpoint for a known year or month. A missing date stays unknown."""
    if value is None:
        return None
    if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", value):
        raise ValueError(f"Invalid date {value}")
    year, month, day = (value.split("-") + [None, None])[:3]
    y, m = int(year), int(month or 12)
    return date(y, m, int(day) if day else calendar.monthrange(y, m)[1])


def read_records():
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return obj

    rows = json.loads((HERE / "records.json").read_bytes(), object_pairs_hook=unique)
    seen = set()
    for key, row in rows.items():
        if not re.fullmatch(r"[a-z0-9-]+", key) or not row["versions"]:
            raise ValueError(f"Invalid record {key}")
        latest(row["date"])
        if not all(row[k].strip() for k in ("country", "author", "kind", "statement", "open")):
            raise ValueError(f"Incomplete {key}")
        for lang, src in row["versions"].items():
            latest(src["edition"])
            if not re.fullmatch(r"(en|fr|zh)(-[a-z]+)?", lang) or src["format"] not in {
                "html",
                "pdf",
                "docx",
            }:
                raise ValueError(f"Unknown format or language {key}")
            if src["format"] == "pdf" and src.get("page", 0) < 1:
                raise ValueError(f"Missing page {key}")
            if "page_image" in src and (
                src["format"] != "pdf"
                or "checks" in src
                or "page_checks" in src
                or not re.fullmatch(r"[0-9a-f]{64}", src["page_image"])
            ):
                raise ValueError(f"Invalid scan metadata {key}")
            for page, phrases in src.get("page_checks", {}).items():
                if src["format"] != "pdf" or int(page) < 1 or not phrases:
                    raise ValueError(f"Invalid additional page {key}")
            if not src["location"].strip() or not src["quote"].strip():
                raise ValueError(f"Missing passage {key}")
            if not src["url"].startswith("https://") or src["bytes"] <= 0:
                raise ValueError(f"Missing archive metadata {key}")
            digest = src["sha256"]
            if digest in seen or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"Check repeated or invalid source {key}")
            seen.add(digest)
    if not rows:
        raise ValueError("Empty register")
    for row in rows.values():
        for relation in ("flags", "withdraws"):
            if relation not in row:
                continue
            old = rows[row[relation]]
            if (
                old["kind"] != "draft"
                or row["kind"] != {"flags": "announcement", "withdraws": "withdrawal"}[relation]
                or row["country"] != old["country"]
                or latest(row["date"]) < latest(old["date"])
            ):
                raise ValueError(f"Invalid {relation} link")
    return rows


def select(rows, country=None, through=None):
    """A date filter on recorded editions, not a reconstruction of historic availability."""
    for key, row in rows.items():
        if country and row["country"] != country:
            continue
        if through and (not row["date"] or latest(row["date"]) > through):
            continue
        versions = {
            lang: src
            for lang, src in row["versions"].items()
            if not through or (src["edition"] and latest(src["edition"]) <= through)
        }
        if versions:
            yield key, {**row, "versions": versions}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ignore = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.ignore += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"}:
            self.ignore = max(0, self.ignore - 1)

    def handle_data(self, data):
        if not self.ignore:
            self.parts.append(data)


def visible(rows, history=False):
    """Calculate status only after restricting the available dates and editions."""
    flags = {r["flags"] for r in rows.values() if "flags" in r}
    withdrawn = {r["withdraws"] for r in rows.values() if "withdraws" in r}
    for key, row in sorted(rows.items(), key=lambda item: (item[1]["date"] or "z", item[0])):
        kind = row["kind"]
        if key in withdrawn:
            if not history:
                continue
            kind = "withdrawn draft"
        elif key in flags:
            kind = "draft with announced withdrawal"
        yield key, {**row, "kind": kind}


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).split())


def passage(path, src):
    with path.open("rb") as f:
        if (
            path.stat().st_size != src["bytes"]
            or hashlib.file_digest(f, "sha256").hexdigest() != src["sha256"]
        ):
            raise ValueError(f"Changed archive {path.name}")
    if src["format"] == "pdf":
        pages = PdfReader(path).pages
        page = pages[src["page"] - 1]
        raw = page.extract_text()
        if "page_image" in src:
            # A scan lacks a text layer. Check the exact image read by the reviewer.
            images = page["/Resources"]["/XObject"]
            if raw.strip() or len(images) != 1:
                raise ValueError(f"Expected a single scanned image in {path.name}")
            scan = images[next(iter(images))]
            if scan["/Subtype"] != "/Image" or (
                hashlib.sha256(scan.get_data()).hexdigest() != src["page_image"]
            ):
                raise ValueError(f"Changed scan {path.name}")
            return None
        for page, phrases in src.get("page_checks", {}).items():
            extra = normalize(pages[int(page) - 1].extract_text())
            for phrase in phrases:
                if normalize(phrase) not in extra:
                    raise ValueError(f"Missing {phrase!r} in {path.name} page {page}")
    elif src["format"] == "docx":
        with zipfile.ZipFile(path) as z:
            xml = ElementTree.fromstring(z.read("word/document.xml"))
        raw = " ".join("".join(p.itertext()) for p in xml.findall(".//{*}p"))
    else:
        html = Text()
        html.feed(path.read_text(encoding="utf-8"))
        html.close()
        raw = " ".join(html.parts)
    text = normalize(raw)
    if normalize(src["quote"]) not in text:
        raise ValueError(f"Missing passage {path.name}")
    return text


def verify(root, rows):
    """Check bytes and selected phrases. Interpretation requires reading the sources."""
    count = 0
    for key, row in rows.items():
        for lang, src in row["versions"].items():
            path = root / f"{key}.{lang}.{src['format']}"
            text = passage(path, src)
            for extra in src.get("checks", []):
                if normalize(extra) not in text:
                    raise ValueError(f"Missing check {extra!r} in {path.name}")
            count += 1
    if not count:
        raise ValueError("No archives checked")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="directory with the pinned private inputs")
    parser.add_argument("--country", type=str.upper)
    parser.add_argument("--through", type=date.fromisoformat)
    parser.add_argument("--history", action="store_true", help="also display withdrawn drafts")
    args = parser.parse_args()
    rows = dict(select(read_records(), args.country, args.through))
    if not rows:
        parser.error("No matching records")
    if args.check:
        count = verify(args.check, rows)
        scans = sum(
            "page_image" in src for row in rows.values() for src in row["versions"].values()
        )
        print(f"Matched {count} source files. Text checks {count - scans}, scan checks {scans}.")
    else:
        rows = dict(visible(rows, args.history))
        if not rows:
            parser.error("No visible records")
        for key, row in rows.items():
            print(f"\n{key} · {row['date'] or 'undated'} · {row['author']} · {row['kind']}")
            print(row["statement"], row["open"])
            for lang, src in row["versions"].items():
                print(f"  {lang} · {src['edition'] or 'undated'} · {src['location']}")
                print(f"  {src['quote']} · {src['url']}")
    counts = Counter(r["country"] for r in rows.values())
    print(f"{len(rows)} records · {dict(sorted(counts.items()))}")


if __name__ == "__main__":
    main()
