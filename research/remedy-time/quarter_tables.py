"""Read NHTSA quarterly tables in both layouts. Preserve dates and revisions."""

import calendar
import re
import sys
from collections import defaultdict
from datetime import date, datetime

from frame import HERE, read, require
from pypdf import PdfReader

sys.path.insert(0, str(HERE.parents[1]))
try:
    from data.evidence import anchors, archived
finally:
    sys.path.pop(0)

MONTH = r"[A-Za-z]{3} \d{1,2}, \d{4}"
ROW = re.compile(
    rf"(\d+) ({MONTH}) (?:({MONTH}) )?(\d{{4}})-([1-4]) "
    r"([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+)"
)
COLUMNS = ("population", "done", "unreachable", "removed")


def one(pattern, text):
    values = re.findall(pattern, text, re.I | re.M)
    require(len(values) == 1, f"expected one {pattern}")
    return values[0]


def stamp(value):
    return datetime.strptime(value, "%b %d, %Y").date().isoformat()


def table(text, code):
    clean = "\n".join(" ".join(line.split()) for line in text.splitlines())
    nhtsa = one(r"^Recall (?:Quarterly|Annual) Report (\d\dV-?\d{3})$", clean)
    require(nhtsa.replace("-", "") == code, "campaign identifier")
    notice = stamp(one(rf"^Owner Notification Beginning Date *: *({MONTH})$", clean))
    updated = stamp(one(rf"^This Document Last Updated *: *({MONTH})$", clean))
    header = one(r"^(Report # Submission Date .*Total Removed)$", clean)
    require(
        header.replace("Update Date ", "")
        == "Report # Submission Date Report Quarter Recall Population "
        "Total Remedied Total Unreachable Total Removed",
        "column order",
    )
    rows = []
    for line in clean.split(header)[1].splitlines():
        if line.lower().startswith(("annual", "this document", "definitions")):
            break
        if not line:
            continue
        mo = ROW.fullmatch(line)
        require(mo is not None, f"unparsed quarterly line for {code}")
        seq, filed, revised, year, q, *values = mo.groups()
        require(bool(revised) == ("Update Date" in header), "update column")
        month = int(q) * 3
        end = date(int(year), month, calendar.monthrange(int(year), month)[1])
        row = dict(
            number=int(seq),
            end=end.isoformat(),
            filed=stamp(filed),
            updated=stamp(revised) if revised else None,
        )
        for key, number in zip(COLUMNS, values, strict=True):
            value = int(number.replace(",", ""))
            require(number in (str(value), f"{value:,}"), "digit groups")
            row[key] = value
        rows.append(row)
    require(rows, "empty quarterly report")
    rows.sort(key=lambda r: r["number"])
    require([r["number"] for r in rows] == list(range(1, len(rows) + 1)), "report numbering")
    return dict(campaign=code, notice=notice, updated=updated, rows=rows)


def pull(root):
    docs = read(HERE / "reports-files.json")["documents"]
    out = {}
    for k, d in docs.items():
        path = archived(root / "reports", k, d)
        code = k.split("-")[0].upper()
        require(f"-{code}-" in d["url"], "document URL")
        anchors(path, d)
        material = PdfReader(path)
        out[k] = table(material.pages[0].extract_text(), code)
    return out


def version(d):
    return d["updated"], max(r["filed"] for r in d["rows"]), len(d["rows"])


def select(reports, codes):
    docs = read(HERE / "reports-files.json")["documents"]
    require(reports and set(reports) == set(docs), "report archive")
    groups = defaultdict(list)
    for k, d in reports.items():
        require(d["campaign"] in codes and d["campaign"] == k[:6].upper(), "campaign")
        groups[d["campaign"]].append(k)
    chosen = {}
    prior = 0
    conflict = []
    for code, keys in sorted(groups.items()):
        best = max(version(reports[k]) for k in keys)
        chosen[code] = min(
            (k for k in keys if version(reports[k]) == best), key=lambda k: docs[k]["url"]
        )
        seen = {}
        for k in sorted(keys, key=lambda k: version(reports[k])):
            for r in reports[k]["rows"]:
                q = r["end"]
                if q in seen:
                    prior += 1
                    prev, old = seen[q]
                    changes = [c for c in COLUMNS if r[c] != old[c]]
                    if changes:
                        conflict.append([code, q, prev, k, changes])
                seen[q] = (k, r)
    return dict(
        chosen=chosen, missing=sorted(set(codes) - set(groups)), repeated=prior, changes=conflict
    )
