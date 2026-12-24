"""Offline evidence audit. Feed the saved documents, never a live replacement."""

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from pypdf import PdfReader
from scorecard import CHAPTERS, ROUTES, adverse_flips, recount, require

HERE = Path(__file__).parent
CUTOFF = date(2026, 12, 23)
FORMATS = {"html": "html", "source": "html", "excerpt": "txt", "pdf": "pdf", "json": "json"}
# Printed first pages in the contents, then the closing essay.
STARTS = (
    23,
    43,
    69,
    91,
    133,
    171,
    201,
    235,
    253,
    289,
    319,
    363,
    417,
    449,
    503,
    517,
    545,
    581,
    619,
    641,
    663,
    691,
    717,
    731,
    745,
    765,
    829,
    845,
    861,
    869,
    883,
)


def read(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), f"Duplicate JSON key in {path.name}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def evidence():
    records = read(HERE / "evidence.json")
    require(
        records and len({r["sha256"] for r in records.values()}) == len(records),
        "Empty or duplicate evidence",
    )
    for key, r in records.items():
        require(
            re.fullmatch("[a-z][a-zA-Z0-9]*", key) and r["format"] in FORMATS,
            f"Invalid source {key}",
        )
        require(r["url"].startswith("https://") and r["title"] and r["location"], key)
        require(r["bytes"] > 0 and re.fullmatch("[a-f0-9]{64}", r["sha256"]), key)
        if r["issued"]:
            parts = r["issued"].split("-")
            require(date.fromisoformat("-".join(parts + ["01"] * (3 - len(parts)))) <= CUTOFF, key)
        require(bool(r["checks"]) == (r["format"] != "json"), f"Missing check {key}")
        for anchor in r["checks"]:
            require(anchor["text"].strip(), key)
            if r["format"] == "pdf":
                require(anchor["page"] >= 1, key)
    return records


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


def normalized(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def archived(root, key, r):
    path = root / f"{key}.{FORMATS[r['format']]}"
    with path.open("rb") as f:
        require(
            path.stat().st_size == r["bytes"]
            and hashlib.file_digest(f, "sha256").hexdigest() == r["sha256"],
            f"Changed input {path.name}",
        )
    return path


def anchors(path, r):
    if r["format"] == "pdf":
        pages = PdfReader(path).pages
    else:
        raw = path.read_text(encoding="utf-8")
        if r["format"] == "html":
            parser = Text()
            parser.feed(raw)
            parser.close()
            raw = " ".join(parser.parts)
    for marker in r["checks"]:
        value = pages[marker["page"] - 1].extract_text() if r["format"] == "pdf" else raw
        require(normalized(marker["text"]) in normalized(value), f"Check {path.name} at {marker}")


def compare_books(first, second):
    """Return one-based PDF positions with unequal extracted text, including blanks."""
    require(len(first.pages) == len(second.pages) == 922, "Unexpected length")
    expected = [str(i) for i in range(1, 888)]
    for book in (first, second):
        require(book.page_labels[33:920] == expected, "Printed page offset changed")
    different = []
    blank = []
    for i, (a, b) in enumerate(zip(first.pages, second.pages, strict=True), 1):
        text = a.extract_text()
        if 34 <= i <= 920 and not text.strip():
            blank.append(i - 33)
        if text != b.extract_text():
            different.append(i)
    # Blank versos, including some before chapter and section openings.
    require(
        blank
        == [
            18,
            22,
            68,
            86,
            132,
            170,
            200,
            252,
            282,
            288,
            580,
            618,
            656,
            662,
            690,
            716,
            744,
            824,
            828,
            844,
            860,
            868,
            882,
        ],
        "Text coverage changed",
    )
    return different


def crosscheck(night, snapshot):
    """Keep the exact exceptions and the small Congress-only subgroup inspectable."""
    pending = {
        r["id"]
        for r in night["objectives"]
        if r["status"] == "implemented" and "not_yet_effective" in r["qualifiers"]
    }
    require(
        pending
        == {"limit-cwa-section-401-certification", "restore-2021-independent-contractor-rule"},
        "Recheck future effective dates",
    )
    selected = {
        r["id"]
        for r in snapshot["items"]
        if r["chapter"] != "00"
        and r["tracked"]
        and not r.get("restates_ids")
        and r["requires_congress"] == "yes"
        and r["stage"] in {"completed", "implemented"}
    }
    require(
        selected == {"c05-05", "c08-03", "c09-06", "c11-08", "c14-13"},
        "Recheck the five congressional matches",
    )


def check_data(root, records, saved):
    paths = {key: archived(root, key, r) for key, r in records.items()}
    night, snapshot = read(paths["night"]), read(paths["snapshot"])
    require(recount(night, snapshot) == saved, "Aggregates changed")
    crosscheck(night, snapshot)
    for key, r in records.items():
        if r["format"] != "json":
            anchors(paths[key], r)
    diff = compare_books(PdfReader(paths["mandate"]), PdfReader(paths["berkeley"]))
    require(diff == [514], f"Recheck book differences {diff[:10]}")
    n = sum(len(r["checks"]) for r in records.values())
    print(f"{len(paths)} files, {n} markers, 922 page pairs, text differs at PDF {diff[0]}")
    print("Recounted both exports, checked court and effective-date source markers.")


def validate_totals(score):
    n = score["nightshape"]
    s = score["mandate_tracker"]
    for source in (n, s):
        require(sum(source["stages"].values()) == source["tracked"] > 0, "Stage total mismatch")
        require(date.fromisoformat(source["checked"][1]) <= CUTOFF, "Later check")
    require(tuple(s["chapters"]) == CHAPTERS, "Missing or misordered chapter")
    require(s["foreword"] + s["tracked"] == s["listed"], "Exclusions changed")
    for stage, hits in s["stages"].items():
        require(hits == sum(s["stages_by_route"][k][stage] for k in ROUTES), "Route mismatch")
        require(hits == sum(c["stages"][stage] for c in s["chapters"].values()), "Chapter mismatch")
    for k, r in s["routes"].items():
        stages = s["stages_by_route"][k]
        require(sum(stages.values()) == r["total"], k)
        require(r["in_effect"] == stages["completed"] + stages["implemented"], k)
        for metric, count in r.items():
            require(sum(c[k][metric] for c in s["chapters"].values()) == count, k)
    a, b = s["routes"]["no"], s["routes"]["yes"]
    for metric, flips in score["fixed_membership_flips"].items():
        require(flips == adverse_flips(a[metric], a["total"], b[metric], b["total"]), metric)


def report(score):
    n = score["nightshape"]
    s = score["mandate_tracker"]
    print("Nightshape", n["checked"], n["tracked"], n["stages"])
    print("Mandate tracker", s["checked"], s["tracked"], s["stages"])
    for k, r in s["routes"].items():
        print(f"Requires Congress {k:7} {r['in_effect']:3}/{r['total']:3} in effect")
    print("Within chapter", s["matched"])
    print("Minimum adverse flips", score["fixed_membership_flips"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path, help="directory of archived v1 files")
    args = cli.parse_args()
    saved = read(HERE / "scorecard.json")
    validate_totals(saved)
    report(saved)
    if args.check:
        check_data(args.check, evidence(), saved)
