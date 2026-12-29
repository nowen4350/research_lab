"""Read the two very different QuantGov steel archives, keeping future marks closed.

A projection is a *private* JSONL intermediate. Production replay regenerates it
from verified originals. The scoring pass can use the same source readers with
later dates unmasked. There are no live downloads here.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

from objection_archive import DOCKET, LOCAL, SELLERS, private

HERE = Path(__file__).resolve().parent
PREFIX = Path("objection-supply/v1")
CORE = {
    "old.zip": "4105bdcb6acfa192814e76d57fd2fe0eb554957b7a3f917a2dd4fbfe47d9fabf",
    "new.zip": "22c482fbea155aaa89aa986a88ed97cafdd64da6adcc23bef9267047d098f89b",
    "table.xlsx": "6edb6d8bbf8358285175b636f708fcece893a92c157dda85934d05b22206ae16",
}
SHEETS = {
    "requests": ("Steel-Microdata-June-17-rev.xlsx", 62_797, 43),
    "links": ("Steel-Microdata-with-Objections-June-17-rev.xlsx", 70_377, 91),
}
PORTAL = "merged_steel_final.csv"
OLD_END = date(2018, 11, 1)
OLD_TEST = (date(2019, 1, 1), date(2019, 3, 31))
NEW_TEST = (date(2020, 1, 1), date(2020, 3, 31))


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def checked(root, name):
    path = Path(root) / PREFIX / name
    if sha(path) != CORE[name]:
        raise ValueError(f"Wrong source for {name}")
    return path


def as_json(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )


def digest(obj):
    return hashlib.sha256(as_json(obj).encode()).hexdigest()


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
    )


def clean(s):
    return " ".join(unicodedata.normalize("NFKC", str(s or "")).upper().split())


def seller_name(s):
    name = clean(s)
    if name in ("UNITED STATES STEEL CORPOATION", "UNITED STATES STEEL CORPROATION"):
        return SELLERS[1]
    for known in SELLERS:
        if name == known.upper():
            return known
    return name


def number(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def hts(s):
    try:
        code = str(int(float(s)))
    except (ValueError, TypeError, OverflowError):
        return ""
    return code if re.fullmatch(r"7[23]\d{8}", code) and float(s) == int(code) else ""


def request_id(v):
    if not str(v).startswith(DOCKET):
        raise ValueError("Unexpected steel docket")
    return int(v[len(DOCKET) :])


@lru_cache(maxsize=4000)
def us_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    month, day, year = map(int, v.split("/"))
    return date(year, month, day)


def parse_marks(v):
    """Parse the repeating seller, STEEL, date triples in portal CSV cells."""
    if not v:
        return []
    if not (v.startswith("{") and v.endswith("}")):
        raise ValueError("Invalid portal cell")
    data = next(csv.reader([v[1:-1]], strict=True))
    if not data or len(data) % 3 or set(data[1::3]) != {"STEEL"}:
        raise ValueError("Unknown objection triple structure")
    return list(zip(data[::3], data[2::3], strict=True))


@lru_cache(maxsize=5000)
def mark_dates(code):
    """Month/day have no padding. Retain both readings where ambiguous."""
    candidates = set()
    if 6 <= len(code) <= 8 and code.isdigit():
        for n in (1, 2):
            if 1 <= len(code) - 4 - n <= 2:
                try:
                    candidates.add(date(int(code[-4:]), int(code[:n]), int(code[n:-4])))
                except ValueError:
                    continue
    return sorted(candidates)


@dataclass(frozen=True, slots=True)
class Request:
    doc: int
    day: date
    code: str
    buyer: str
    kg: float | None
    unavailable: float | None
    origins: tuple
    portions: tuple
    received: str
    product: str

    @property
    def china(self):
        return "CHINA" in self.origins

    @property
    def sole_china(self):
        return set(self.origins) == {"CHINA"}

    @property
    def tonnes(self):
        return (self.kg or 0) / 1000


@dataclass(frozen=True, slots=True)
class Site:
    city: str
    state: str
    capacity: float | None
    utilization: float | None
    days: float | None


@dataclass(frozen=True, slots=True)
class Claim:
    doc: int
    seller: str
    kg: float | None = None
    code: str = ""
    current: str = ""
    similar: str = ""
    sites: tuple = ()
    stamp: str = ""


@dataclass
class Book:
    requests: dict = field(default_factory=dict)
    claims: dict = field(default_factory=lambda: defaultdict(list))
    flags: dict = field(default_factory=dict)
    audit: Counter = field(default_factory=Counter)

    def pairs(self, until=OLD_END):
        for k, obs in self.claims.items():
            req = self.requests[k]
            if req.day <= until:
                for claim in obs:
                    yield req, claim


def supply_records(book):
    for req, claim in book.pairs():
        yield req.doc, req.code, req.kg or 0, claim.doc, claim.seller


def request(r, portal=False):
    origins = tuple(clean(r[f"origin_{i}"]) for i in range(1, 6))
    parts = tuple(number(r[f"quantity_{i}"]) for i in range(1, 6))
    unavail = number(r["percent"])
    if unavail is not None and portal:
        unavail /= 100
    if unavail is not None and unavail > 1:
        unavail = None
    return Request(
        int(r["id"]) if portal else request_id(r["id"]),
        us_date(r["received_date" if portal else "posted_date"]),
        hts(r["hts"]),
        clean(r["company"]),
        number(r["total_amount"]),
        unavail,
        tuple(t for t in origins if t not in {"", "N/A", "-999", "NONE", "NA"}),
        tuple(zip(origins, parts, strict=True)),
        str(r["received_date"]),
        clean(r["product_type"]),
    )


def yes_no(v):
    v = clean(v)
    return v if v in ("YES", "NO") else ""


def claim_from(r):
    sites = []
    for j in range(1, 9):
        days = {3: "days1", 4: "days2", 7: "substituteday3", 8: "substituteday4"}.get(j)
        sites.append(
            Site(
                clean(r[f"city{j}"]),
                clean(r[f"state{j}"]),
                number(r[f"capacity{j}"]),
                number(r[f"utilization{j}"]),
                number(r.get(days)),
            )
        )
    return Claim(
        request_id(r["objection_id"]),
        seller_name(r["objection_company"]),
        number(r["objection_quantity"]),
        hts(r["objection_hts"]),
        yes_no(r["currently"]),
        yes_no(r["similiar"]),
        tuple(sites),
    )


def disposition(r):
    keys = [
        "approved",
        "denied",
        "denied_incomplete",
        "denied_country",
        "denied_production",
        "pending",
    ]
    return tuple(key for key in keys if int(r[key] or 0) == 1)


def old_rows(root, which):
    import openpyxl

    filename, n, width = SHEETS[which]
    with (
        zipfile.ZipFile(checked(root, "old.zip")) as archive,
        io.BytesIO(archive.read(filename)) as raw,
    ):
        wb = openpyxl.load_workbook(raw, data_only=True, read_only=True, keep_links=False)
        try:
            sheet = wb.active
            if sheet.max_row != n + 1 or sheet.max_column != width:
                raise ValueError("Unexpected steel workbook dimensions")
            reader = iter(sheet.values)
            header = tuple(k.lower() for k in next(reader))
            if len(set(header)) != width:
                raise ValueError("Duplicate column")
            count = 0
            for row in reader:
                count += 1
                yield header, row
            if count != n:
                raise ValueError("Wrong steel row count")
        finally:
            wb.close()


def portal_rows(root):
    with (
        zipfile.ZipFile(checked(root, "new.zip")) as archive,
        io.TextIOWrapper(archive.open(PORTAL), encoding="utf-8", newline="") as f,
    ):
        reader = csv.reader(f)
        names = [k.lower() for k in next(reader)]
        if len(names) != len(set(names)) or len(names) != 36:
            raise ValueError("Unexpected portal header")
        for row in reader:
            yield names, row


# Fields read for a future request. No counts, linked seller, status or explanations.
PRE = set(
    [
        "id",
        "posted_date",
        "received_date",
        "hts",
        "company",
        "percent",
        "total_amount",
        "product_type",
    ]
    + [f"{k}_{i}" for k in ("quantity", "origin") for i in range(1, 6)]
)


def project(root, target, which, *, reveal=False):
    """Generate one private projection. Keep stages separate on disk."""
    portal = which == "portal"
    years = NEW_TEST if portal else OLD_TEST
    data = portal_rows(root) if portal else old_rows(root, which)
    target = private(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    n = 0
    with temp.open("w") as output:
        for header, row in data:
            when = us_date(row[header.index("received_date" if portal else "posted_date")])
            test = years[0] <= when <= years[1]
            dev = when.year == years[0].year - 1
            if not (test if reveal else dev or (test and which != "links")):
                continue
            if not n:
                output.write(as_json(header) + "\n")
            if test and not reveal:
                row = [v if k in PRE else None for k, v in zip(header, row, strict=True)]
            output.write(as_json(row) + "\n")
            n += 1
    if not n:
        raise ValueError("Empty projection")
    temp.replace(target)
    print(which, n, sha(target), flush=True)


def filename(work, which, reveal=False):
    return work / (which + ("-test" if reveal else "-development") + ".jsonl")


def rows(src):
    with src.open() as f:
        header = json.loads(next(f))
        for row in f:
            yield dict(zip(header, json.loads(row), strict=True))


def old_book(work, *, reveal=False):
    book = Book()
    for r in rows(filename(work, "requests", reveal)):
        req = request(r)
        if req.doc in book.requests:
            raise ValueError("Duplicate request in standalone sheet")
        book.requests[req.doc] = req
        if req.day.year == 2018 or reveal:
            book.flags[req.doc] = disposition(r)
    seen = set()
    seen_claims = set()
    for r in rows(filename(work, "links", reveal)):
        req = request(r)
        doc = req.doc
        if doc not in book.requests:
            raise ValueError("Orphan objection link")
        previous = book.requests[doc]
        flags = disposition(r)
        if doc not in seen:
            for attr in Request.__slots__:
                if getattr(req, attr) != getattr(previous, attr):
                    book.audit["sheet_diff_" + attr] += 1
            if book.flags[doc] != flags:
                book.audit["sheet_diff_disposition"] += 1
            seen.add(doc)
        if r["objection_id"]:
            claim = claim_from(r)
            if claim.doc in seen_claims:
                raise ValueError("Repeated objection ID")
            seen_claims.add(claim.doc)
            book.claims[doc].append(claim)
        elif number(r["objections"]):
            book.audit["nonzero_count_without_id"] += 1
    if seen != set(book.flags):
        raise ValueError("Request menu and linked sheet disagree")
    return book


def portal_book(work, *, reveal=False):
    book = Book()
    for r in rows(filename(work, "portal", reveal)):
        req = request(r, portal=True)
        if req.doc in book.requests:
            raise ValueError("Duplicate portal ID")
        book.requests[req.doc] = req
        if reveal or req.day.year == 2019:
            for name, stamp in parse_marks(r["objections"]):
                book.claims[req.doc].append(Claim(0, seller_name(name), stamp=stamp))
                book.audit["marks"] += 1
                if clean(name) != clean(seller_name(name)):
                    book.audit["name_corrected"] += 1
    return book


def snapshot(root, work=LOCAL / "development"):
    checked(root, "old.zip")
    return old_book(work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--reveal", action="store_true")
    args = parser.parse_args()
    for which in ("portal", "requests", "links"):
        project(args.root, filename(args.work, which, args.reveal), which, reveal=args.reveal)


if __name__ == "__main__":
    main()
