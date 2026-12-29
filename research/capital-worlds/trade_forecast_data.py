"""Dated Census FT900A releases. No live lookups during replay or forecast fitting."""

import calendar
import hashlib
import json
import logging
import re
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = Path(".local/trade-forecast/v1")
BASE = "https://www.census.gov/foreign-trade/"
STEEL = BASE + "Press-Release/steel/"
CLASSES = ("alloy", "stainless", "carbon")
TITLES = ("", "ALLOY ", "STAINLESS ", "CARBON (NON-ALLOY) ")
START = 2011
LAST = (2026 - START) * 12 + 9
FUTURE = (2027 - START) * 12
ORIGIN_DAY = 28
# Missing cover, wrong release year, wrong statistical year, image-only cover.
COMPANION = {"1105", "1911", "2101", "2212"}
MONTHS = tuple(m.upper() for m in calendar.month_name)
DATE = re.compile(r"8:30 A\.?M\.?.{1,33}?([A-Z]+) (\d{1,2}), (20\d\d)\b")
NUMBER = re.compile(r"(?:\d+|\d{1,3}(?:,\d{3})+)")


def month(t: int, day: int = 1) -> date:
    return date(START + t // 12, t % 12 + 1, day)


def ym(t: int) -> str:
    return month(t).isoformat()[:7]


def tag(t: int) -> str:
    return month(t).strftime("%y%m")


def cutoff(target: int) -> date:
    """Midnight Eastern. Only releases strictly before this date are available."""
    return month(target - 1, ORIGIN_DAY)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(data) -> bytes:
    line = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return (line + "\n").encode()


def pretty(data) -> bytes:
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def check(ok, message):
    if not ok:
        raise ValueError(message)


@dataclass(frozen=True)
class Report:
    """Current-column values only. Each vector puts China first, then all other origins."""

    t: int
    release: date
    tonnes: tuple[int, ...]
    usd_k: tuple[int, ...]


def norm(text):
    return " ".join(text.upper().split())


def release_date(t, cover, companion=""):
    """Fail closed on unknown dates. Use four named FT900 companion covers."""
    code = tag(t)
    ref = month(t)
    text = norm(cover)
    expected = f"{MONTHS[ref.month]} {ref.year}"
    if code in COMPANION:
        text = norm(companion)
        label = "DECEMBER AND ANNUAL 2022" if code == "2212" else expected
        check(label in text and "TRADE IN GOODS AND SERVICES" in text, f"{code} companion")
    else:
        check(expected in text and "FINAL" in text and "STEEL PRODUCTS" in text, f"{code} cover")
    hit = DATE.search(text)
    check(hit, f"{code} release date")
    name, day, year = hit.groups()
    published = date(int(year), MONTHS.index(name), int(day))
    check(published >= month(t + 1), f"{code} release before month end")
    return published


def cells(text, label):
    lines = [line.split() for line in text.splitlines() if line.strip().startswith(label + " ")]
    check(len(lines) == 1, f"Expected one {label} row")
    values = lines[0][len(label.split()) :]
    check(len(values) in (8, 12) and all(NUMBER.fullmatch(v) for v in values), f"Bad {label} row")
    return tuple(int(v.replace(",", "")) for v in values[:6])


def exhibit(t, i, text):
    header = norm(text).split("TOTAL CENSUS BASIS", 1)[0]
    exhibit_id = ("2", "2A", "2B", "2C")[i]
    expected = f"EXHIBIT {exhibit_id}. U.S. IMPORTS FOR CONSUMPTION OF {TITLES[i]}STEEL PRODUCTS"
    check(expected in header and "NOT SEASONALLY ADJUSTED" in header, "Wrong exhibit")
    check("QUANTITY IN METRIC TONS/VALUE IN THOUSANDS OF DOLLARS" in header, "Wrong units")
    check("FINAL FINAL FINAL FINAL" in header and "AREAS QUANTITY VALUE" in header, "Columns")
    dates = header.split("ROUNDING.")[-1]
    names = [n for n in re.findall(r"\b[A-Z]+\b", dates) if n in MONTHS]
    years = re.findall(r"\b20\d\d\b", header)
    ref = month(t)
    # Ignore the separate year-to-date label (wrong in March 2016).
    pair = [MONTHS[ref.month], MONTHS[month(t - 1).month]]
    check(names[-4:] == pair * 2, f"Month mismatch {ym(t)}")
    check(years and years[0] == str(ref.year), f"Year mismatch {ym(t)}")
    return cells(text, "China"), cells(text, "Total Census Basis")


def parse(t, pages, companion=""):
    published = release_date(t, pages[0], companion)
    # Some early files put the total after the three classes.
    order = sorted(pages[1:], key=lambda text: norm(text).partition("EXHIBIT ")[2])
    tables = [exhibit(t, i, text) for i, text in enumerate(order)]
    check(len(tables) == 4, "Need exhibits 2 and 2a–c")
    total, *classes = tables
    vectors = []
    for k in (0, 1):
        for country in (0, 1):
            difference = total[country][k] - sum(row[country][k] for row in classes)
            check(abs(difference) <= 2, f"{ym(t)} totals do not reconcile")
        china = [row[0][k] for row in classes]
        rest = [row[1][k] - row[0][k] for row in classes]
        check(min(china + rest) >= 0, "Invalid class totals")
        vectors.append(tuple(china + rest))
    return Report(t, published, *vectors), tables


def read_pdf(t, file: Path, companion: Path | None = None):
    pdf = PdfReader(file)
    code = tag(t)
    check(len(pdf.pages) == (10 if code == "1105" else 11), f"{code} page count")
    # October 2015 puts the cover after Exhibit 1. May 2011 omits it altogether.
    start = len(pdf.pages) - 6
    pages = [pdf.pages[1 if code == "1510" else 0].extract_text()]
    pages.extend(pdf.pages[j].extract_text() for j in range(start, start + 4))
    extra = PdfReader(companion).pages[0].extract_text() if companion else ""
    report, tables = parse(t, pages, extra)
    if t <= LAST:
        stamp = pdf.metadata.modification_date or pdf.metadata.creation_date
        check(stamp is not None, f"{code} missing file date")
        # Do not infer publication from metadata. Reject a copy that appears to
        # have changed after the first origin where it enters the information set.
        eligible = t + 3
        while report.release >= cutoff(eligible):
            eligible += 1
        check(stamp.date() < cutoff(eligible), f"{code} later vintage")
    return report, tables


def sources():
    for t in range(LAST + 1):
        code = tag(t)
        name = f"steelf_{code}.pdf"
        yield name, STEEL + name
        if code in COMPANION:
            name = f"ft900_{code}.pdf"
            yield name, BASE + "Press-Release/ft900/" + name
    for path in (
        "schedule.html",
        "Press-Release/steel_hist.html",
        "Press-Release/steel_index.html",
        "guide/sec2.html",
    ):
        yield path.rsplit("/", 1)[-1], BASE + path


def manifest(root: Path) -> dict:
    return {name: [url, sha((root / "input" / name).read_bytes())] for name, url in sources()}


def archive(root: Path):
    """Parse every primary report. Prior comparison columns are used only for a revision audit."""
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    directory = root / "input"
    history = []
    tables = []
    revisions = Counter()
    lags = []
    for t in range(LAST + 1):
        code = tag(t)
        extra = directory / f"ft900_{code}.pdf" if code in COMPANION else None
        try:
            row, current = read_pdf(t, directory / f"steelf_{code}.pdf", extra)
        except Exception as error:
            raise ValueError(f"{ym(t)} extraction failure") from error
        check(not history or history[-1].release <= row.release, "Unordered releases")
        history.append(row)
        lags.append((row.release - month(t + 1)).days + 1)
        for delta, offset in ((1, 2), (12, 4)):
            if t < delta:
                continue
            for i in range(1, 4):
                for country in (0, 1):
                    for k, field in enumerate(("tonnes", "usd_k")):
                        prefix = f"{delta}m_{field}"
                        old = tables[t - delta][i][country][k]
                        new = current[i][country][k + offset]
                        revisions[prefix + "_n"] += 1
                        revisions[prefix + "_changed"] += int(old != new)
                        revisions[prefix + "_max_abs"] = max(
                            revisions[prefix + "_max_abs"], abs(new - old)
                        )
        tables.append(current)
    audit = {
        "lag_days_min_median_max": [min(lags), statistics.median(lags), max(lags)],
        "repeated_cells": dict(revisions),
        "month_count": len(history),
        "present_cells": len(history) * 4 * 2 * 2,
    }
    return history, audit


def panel_bytes(history):
    return b"".join(encode({**asdict(row), "release": row.release.isoformat()}) for row in history)


def extract(root: Path, lock: dict | None):
    documents = manifest(root)
    if lock is not None:
        check(documents == lock["documents"], "Census archive has changed")
    history, audit = archive(root)
    raw = panel_bytes(history)
    result = {"documents": documents, "audit": audit, "panel_sha256": sha(raw)}
    if lock is not None:
        check(lock == result, "Archive replay mismatch")
    work = root / "work"
    work.mkdir(exist_ok=True)
    (work / "panel.jsonl").write_bytes(raw)
    return result


def read_panel(root: Path, digest: str) -> list[Report]:
    raw = (root / "work" / "panel.jsonl").read_bytes()
    check(sha(raw) == digest, "Panel digest mismatch. Rebuild from the locked sources.")
    rows = [json.loads(line) for line in raw.splitlines()]
    return [
        Report(x["t"], date.fromisoformat(x["release"]), tuple(x["tonnes"]), tuple(x["usd_k"]))
        for x in rows
    ]
