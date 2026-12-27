"""Check one dated passage shared between a field report and US doctrine."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent


def selection(text):
    words = " ".join(re.findall("[a-z]+", text.lower()))
    start, end = "motivating factors", "foreign forces"
    if words.count(start) != 1:
        raise ValueError("Expected one start on the selected page")
    before, tail = words.split(start)
    passage, marker, after = tail.partition(end)
    if not marker or end in after:
        raise ValueError("Ambiguous endpoint")
    return before.split()[-4:], start + passage + marker


def compare(field, joint):
    intro, report = selection(field)
    lead, doctrine = selection(joint)
    if report != doctrine or intro == lead:
        raise ValueError("Recheck text reuse and attribution")
    return {
        "tokens": len(report.split()),
        "sha256_ascii": hashlib.sha256(report.encode("ascii")).hexdigest(),
        "field_has_attribution": intro == ["respondents", "indicated", "that", "the"],
        "joint_has_attribution": lead == ["respondents", "indicated", "that", "the"],
    }


def rebuild(root):
    pages = []
    manifest = read(HERE / "helmand-files.json")
    for key, page in [("field", 8), ("joint", 33)]:
        path = archived(root / "helmand/v1", key, manifest[key])
        anchors(path, manifest[key], compact=True)
        pages.append(PdfReader(path).pages[page - 1].extract_text())
    return compare(*pages)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json and args.root:
        print(json.dumps(rebuild(args.root), indent=2))
        return
    saved = read(HERE / "helmand.json")
    if saved["tokens"] != 105 or not re.fullmatch("[a-f0-9]{64}", saved["sha256_ascii"]):
        raise ValueError("Review the recorded comparison")
    if not saved["field_has_attribution"] or saved["joint_has_attribution"]:
        raise ValueError("Review the wording before the claim")
    if args.root and rebuild(args.root) != saved:
        raise ValueError("Archived passages differ")
    print(
        "Verified 105 matching tokens and different lead-ins",
        "from both archives" if args.root else "in the saved record",
    )


if __name__ == "__main__":
    main()
