"""Read the historical index in stages. Use dates strictly before the posting day."""

import re
import unicodedata
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from itertools import groupby

from filing_inputs import checked

DATES = {
    1: (date(2018, 7, 11), date(2018, 10, 9), date(2019, 12, 20)),
    2: (date(2018, 9, 18), date(2018, 12, 18), date(2020, 7, 8)),
}
DOCKET = {1: "USTR-2018-0025", 2: "USTR-2018-0032"}
HEADER = (
    "Doc Type",
    "Request Doc-ID",
    "Organization Name",
    "10-Digit HTS",
    "Date Posted",
    "Response Closes",
    "Reply Closes",
    "Stages",
)
TERMINAL = {"Granted": 1, "Denied": 0}
EARLY = (DATES[2][0] - DATES[1][0]).days


def organization(raw):
    return " ".join(unicodedata.normalize("NFKC", raw or "").casefold().split())


def as_date(raw):
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    return datetime.strptime(str(raw).strip(), "%m/%d/%Y").date()


@dataclass(frozen=True)
class Post:
    doc: int
    name: str
    code: str
    day: date
    status: str | None = None

    @property
    def pair(self):
        return self.name, self.code

    @property
    def label(self):
        return TERMINAL[self.status]


def decode(row, n):
    kind, doc, org, code, posted = row[:5]
    current = as_date(posted)
    if (
        kind != "REQUEST"
        or not re.fullmatch(DOCKET[n] + r"-\d{4,6}", str(doc))
        or not DATES[n][0] <= current <= DATES[n][2]
    ):
        raise ValueError("Unexpected docket, record type or date")
    if isinstance(code, float) and code.is_integer():
        code = int(code)
    code = str(code).strip()
    if re.fullmatch(r"\d{4}\.\d\d\.\d{4}", code):
        code = code.replace(".", "")
    name = organization(org) or f"<unnamed {doc}>"
    status = str(row[7]).strip() if len(row) == 8 else None
    return Post(int(doc.rsplit("-", 1)[1]), name, code, current, status)


def requests(root, n, *, decisions):
    """Limit the iterator to A:E when applying the second forecast rule."""
    import openpyxl

    path = checked(root, f"requests{n}.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        width = len(HEADER) if decisions else 5
        if len(wb.sheetnames) != 1:
            raise ValueError("Unexpected extra worksheet")
        rows = wb.active.iter_rows(max_col=width, values_only=True)
        header = [next(rows) for _ in range(13)]
        if (
            header[-1] != HEADER[:width]
            or header[0][0].strip() != DATES[n][2].strftime("Updated: %m/%d/%Y")
            or header[9][0].strip() != "Granted"
            or header[10][0].strip() != "Denied"
        ):
            raise ValueError("Check status definitions and columns")
        records = [decode(row, n) for row in rows if any(v is not None for v in row)]
    finally:
        wb.close()
    if not records or len({r.doc for r in records}) != len(records):
        raise ValueError("Empty or duplicate docket IDs")
    return sorted(records, key=lambda r: (r.day, r.doc))


@dataclass(frozen=True)
class Arrival:
    post: Post
    first: int
    rivals: int
    own_other: int
    repeats: int
    age: int
    lag: int

    @property
    def initial(self):
        return self.post.doc == self.first


def histories(records, menu, n):
    """Same-day peers do not reveal their arrival, even with lower document IDs."""
    opened, deadline, _ = DATES[n]
    valid = {v.code for v in menu}
    matched = sorted((r for r in records if r.code in valid), key=lambda r: (r.day, r.doc))
    names = defaultdict(set)
    codes = defaultdict(set)
    counts = Counter()
    first = {}
    arrivals = []
    for day, rows in groupby(matched, key=lambda r: r.day):
        batch = list(rows)
        for r in batch:
            arrivals.append(
                Arrival(
                    r,
                    first.setdefault(r.pair, r.doc),
                    len(names[r.code]) - int(r.name in names[r.code]),
                    len(codes[r.name]) - int(r.code in codes[r.name]),
                    counts[r.pair],
                    (day - opened).days,
                    (day - deadline).days,
                )
            )
        for r in batch:
            names[r.code].add(r.name)
            codes[r.name].add(r.code)
            counts[r.pair] += 1
    return arrivals


def calendar(arrivals):
    return sorted(a.lag for a in arrivals if a.initial)


def earlier(calendar_lags, lag):
    return bisect_left(calendar_lags, lag) / len(calendar_lags)


def training_counts(menu, arrivals, *, early=False):
    counts = Counter()
    grants = Counter()
    for row in arrivals:
        if row.initial and (not early or row.age < EARLY):
            counts[row.post.code] += 1
            if not early:
                grants[row.post.code] += row.post.label
    return [counts[v.code] for v in menu], [grants[v.code] for v in menu]
