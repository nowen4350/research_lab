"""Two 2025 municipal environmental lists. Preserve listed unit, district and category."""

import gzip
import html
import re
from collections import Counter

from pypdf import PdfReader

CATEGORIES = ("water", "groundwater", "air", "noise", "soil", "environmental_risk")
SIZES = {"Beijing": (308, 12, 289, 1, 63, 212), "Shanghai": (560, 6, 309, 5, 225, 1221)}


def check(city, rows):
    counts = Counter(row[1] for row in rows)
    if tuple(counts[k] for k in CATEGORIES) != SIZES[city]:
        raise ValueError(f"Unexpected section sizes in {city}")
    return rows


def beijing(text):
    rows = []
    section = -1
    for raw in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.S):
        cells = [
            html.unescape(re.sub("<[^>]+>", "", x)).strip()
            for x in re.findall(r"<td\b[^>]*>(.*?)</td>", raw, re.S)
        ]
        index, district, code, name = cells
        if index == "序号":
            section += 1
            expected = 1
            continue
        if section < 0 or int(index) != expected or not district or not name:
            raise ValueError("Invalid Beijing list sequence")
        rows.append(
            ("Beijing", CATEGORIES[section], expected, district, name, code.upper() or None)
        )
        expected += 1
    return check("Beijing", rows)


def shanghai(pages):
    rows = []
    if len(pages) != 49:
        raise ValueError("Shanghai pagination changed")
    starts = (1, 12, 13, 20, 21, 26)
    for section, start in enumerate(starts):
        expected = 1
        stop = starts[section + 1] if section + 1 < len(starts) else len(pages)
        for page in pages[start:stop]:
            for line in page.splitlines():
                # The chemical industry park has no space after some four-digit indexes.
                m = re.fullmatch(r"(\d+)\s*([^\d\s]\S*)\s+(.+)", line.strip())
                if not m:
                    continue
                index, district, name = m.groups()
                if int(index) != expected:
                    raise ValueError("Invalid Shanghai list sequence")
                name = name.removesuffix(" 危废重点").strip()
                rows.append(("Shanghai", CATEGORIES[section], expected, district, name, None))
                expected += 1
    return check("Shanghai", rows)


def build(db, paths):
    with gzip.open(paths["beijing-2025.html.gz"], "rt", encoding="utf-8") as stream:
        rows = beijing(stream.read())
    rows += shanghai([p.extract_text() for p in PdfReader(paths["shanghai-2025.pdf"]).pages])
    db.execute("""CREATE TEMP TABLE municipal(city VARCHAR,category VARCHAR,ordinal INTEGER,
        district VARCHAR,label VARCHAR,registration VARCHAR,PRIMARY KEY(city,category,ordinal))""")
    db.executemany("INSERT INTO municipal VALUES (?,?,?,?,?,?)", rows)
