"""A distinct information set from dated preliminary steel reports and cancellation calendars."""

import html
import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from pypdf import PdfReader
from trade_forecast_data import (
    FUTURE,
    HERE,
    MONTHS,
    NUMBER,
    ROOT,
    STEEL,
    TITLES,
    check,
    cutoff,
    encode,
    month,
    norm,
    sha,
    tag,
)

DIRECTORY = ROOT.parent / "preliminary"
LEDGER = HERE / "trade_forecast_early_inputs.json"
CALENDARS = (
    "newsroom/press-releases/2019/revised-indicator-calendar.html",
    "economic-indicators/calendar-listview-2025.html",
    "economic-indicators/calendar-listview-2026.html",
)
DATE = re.compile(r"10:00 A\.?M\.?.{1,33}?([A-Z]+) (\d{1,2}), (20\d\d)\b")
ABSENT = {"1811", "1812", "1901", "1902", "1903", "2509", "2510", "2511", "2512", "2601"}


@dataclass(frozen=True)
class Preliminary:
    t: int
    released: date
    modified: date
    tonnes: tuple[int, ...]

    @property
    def usable(self):
        return max(self.released, self.modified)


def calendar_rows(data):
    for row in re.findall(r"<tr\b.*?</tr>", data, re.I | re.S):
        label = norm(html.unescape(re.sub("<[^>]*>", " ", row)))
        if "STEEL" in label and ("CANCELLED" in label or "SUSPENDED" in label):
            yield label


def verify_gaps(folder):
    labels = []
    for path in CALENDARS:
        labels.extend(calendar_rows((folder / Path(path).name).read_text()))
    check(len(labels) == len(ABSENT), "Cancellation count changed")
    for code in ABSENT:
        year, mo = int(code[:2]) + 2000, int(code[2:])
        key = f" {MONTHS[mo]} CANCELLED" if year < 2020 else f" {MONTHS[mo]} {year} "
        check(sum(key in s for s in labels) == 1, f"Unexplained preliminary gap {code}")


def documents():
    for t in range(FUTURE - 1):  # through November 2026
        if tag(t) not in ABSENT:
            name = f"steelp_{tag(t)}.pdf"
            yield name, STEEL + name
    for path in CALENDARS:
        yield Path(path).name, "https://www.census.gov/" + path


def current_tons(text, label):
    rows = [
        line.strip().split() for line in text.splitlines() if line.strip().startswith(label + " ")
    ]
    check(len(rows) == 1, f"Expected one preliminary {label} row")
    cells = rows[0][len(label.split()) :]
    # Prior preliminary column removed in March 2026. It is never read.
    check(len(cells) in (8, 10) and NUMBER.fullmatch(cells[0]), f"Bad preliminary {label}")
    return int(cells[0].replace(",", ""))


def parse_preliminary(t, modified, pages):
    code = tag(t)
    cover = norm(pages[0])
    label = f"{MONTHS[month(t).month]} {month(t).year}"
    match = DATE.search(cover)
    check(label in cover and "PRELIMINARY" in cover and match, f"{code} cover")
    name, day, year = match.groups()
    release = date(int(year), MONTHS.index(name), int(day))
    check(month(t + 1) <= release < month(t + 2), f"{code} date")
    check(len(pages) == 5, f"{code} pages")
    quantities = []
    for i, text in enumerate(pages[1:]):
        number = ("3", "3A", "3B", "3C")[i]
        full = norm(text)
        # In the new files the title and one date label extract after the data.
        title = f"EXHIBIT {number}. U.S. IMPORTS FOR CONSUMPTION OF {TITLES[i]}STEEL PRODUCTS"
        check(title in full and "NOT SEASONALLY ADJUSTED" in full, f"{code} title")
        check("QUANTITY IN METRIC TONS/VALUE IN THOUSANDS OF DOLLARS" in full, f"{code} units")
        head = full.split("TOTAL CENSUS BASIS")[0].split("ROUNDING.")[-1]
        names = [n for n in re.findall(r"\b[A-Z]+\b", head) if n in MONTHS]
        check(names and names[0] == MONTHS[month(t).month], f"{code} month")
        check(str(month(t).year) in full and "PRELIMINARY" in head, f"{code} vintage")
        check("AREAS QUANTITY VALUE" in head, f"{code} columns")
        quantities.append([current_tons(text, label) for label in ("China", "Total Census Basis")])
    totals, *classes = quantities
    for i in (0, 1):
        check(abs(totals[i] - sum(row[i] for row in classes)) <= 2, f"{code} type totals")
    levels = tuple(x for x, _ in classes) + tuple(y - x for x, y in classes)
    check(min(levels) > 0, f"{code} nonpositive preliminary tons")
    return Preliminary(t, release, modified, levels)


def read_early(t, path):
    doc = PdfReader(path)
    start = 10 if tag(t) == "2602" else 9
    check(len(doc.pages) == start + 10, f"Unexpected page count {tag(t)}")
    pages = [doc.pages[i].extract_text() for i in (0, *range(start, start + 4))]
    stamp = doc.metadata.modification_date or doc.metadata.creation_date
    return parse_preliminary(t, stamp.date(), pages)


def rebuild(directory: Path, lock=None):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    folder = directory / "input"
    items = {name: [url, sha((folder / name).read_bytes())] for name, url in documents()}
    if lock is not None:
        check(items == lock["documents"], "Preliminary sources changed")
    verify_gaps(folder)
    records = []
    for t in range(FUTURE - 1):
        if tag(t) in ABSENT:
            continue
        report = read_early(t, folder / f"steelp_{tag(t)}.pdf")
        records.append(
            encode(
                {
                    **asdict(report),
                    "released": report.released.isoformat(),
                    "modified": report.modified.isoformat(),
                }
            )
        )
    data = b"".join(records)
    result = {"documents": items, "panel_sha256": sha(data), "reports": len(records)}
    if lock is not None:
        check(result == lock, "Preliminary extraction changed")
    (directory / "work").mkdir(exist_ok=True)
    (directory / "work" / "early.jsonl").write_bytes(data)
    return result


def preliminary(directory=DIRECTORY, raw=False):
    lock = json.loads(LEDGER.read_bytes())
    if raw:
        rebuild(directory, lock)
    data = (directory / "work" / "early.jsonl").read_bytes()
    check(sha(data) == lock["panel_sha256"], "Preliminary panel mismatch")
    reports = {}
    for line in data.splitlines():
        obj = json.loads(line)
        t = obj["t"]
        reports[t] = Preliminary(
            t,
            date.fromisoformat(obj["released"]),
            date.fromisoformat(obj["modified"]),
            tuple(obj["tonnes"]),
        )
    check(len(reports) == lock["reports"] == 181, "Missing preliminary rows")
    check(all(k == v.t and v.usable >= month(k + 1) for k, v in reports.items()), "Date error")
    return reports


def timely(reports, target):
    report = reports.get(target - 2)
    return report is not None and report.usable < cutoff(target)
