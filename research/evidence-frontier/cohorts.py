"""Flag possible follow-ups that trial IDs miss. Never merge patients automatically."""

import csv
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

DATE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[.,]?\s+(?:\d{1,2},?\s+)?((?:19|20)\d{2})\b",
    re.I,
)
COUNT = re.compile(r"(?<![\d.])(?:\d{1,3},\d{3}|\d{3,6})(?!\d|\.\d)")
FOLLOWUP = re.compile(r"\bfollow[ -]?up\b|updated (?:result|report|analysis)|long[ -]term", re.I)


def clues(text):
    dates = {month.lower() + year for month, year in DATE.findall(text)}
    counts = {int(n.replace(",", "")) for n in COUNT.findall(text)}
    return {(d, n) for d in dates for n in counts if not 1900 <= n <= 2099}


def candidates(records):
    """A month and a number are clues only. A count may refer to a subgroup or arm."""
    tied = defaultdict(list)
    for i, paper in records.items():
        if paper.rct and paper.abstract:
            for topic in set(paper.topics) - {"voi"}:
                for key in clues(paper.abstract):
                    tied[topic, key].append(i)
    pairs = set()
    for ids in tied.values():
        for x, y in combinations(ids, 2):
            a, b = sorted((records[x], records[y]), key=lambda p: p.year)
            if a.year < b.year and FOLLOWUP.search(b.text):
                pairs.add((a.pmid, b.pmid))
    return [
        {
            "earlier": x,
            "later": y,
            "common_id": bool(records[x].registrations & records[y].registrations),
            "direct_citation": x in records[y].refs or y in records[x].refs,
        }
        for x, y in sorted(pairs)
    ]


def review(records):
    with Path(__file__).with_name("cohort_review.csv").open() as file:
        labels = {
            (int(r["earlier"]), int(r["later"])): r["assessment"] for r in csv.DictReader(file)
        }
    rows = candidates(records)
    if not rows:
        raise ValueError("No candidates to check. Inspect screen and date format")
    for row in rows:
        row["assessment"] = labels.get((row["earlier"], row["later"]), "unreviewed")
    return rows
