"""Audit the original steel requests and the *separate* supply fields on objections.

Only inspect normal, unencrypted OOXML. Never execute formulas, load external
links or read identifying or certification data into the analysis.
"""

import io
import math
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from xml.etree import ElementTree

from objection_archive import SELLERS, SLAB_CODES, select, unpack
from objection_inputs import clean, hts, number, supply_records, yes_no

CSI = "CALIFORNIA STEEL INDUSTRIES, INC."
REQUEST_FIELDS = {
    "O6",
    "J28",
    "N28",
    "C32",
    "P32",
    "N33",
    "D34",
    "P35",
    "P36",
    "P37",
    "P38",
    "P39",
    "C48",
    "C57",
    "C58",
    "C66",
    "C75",
    "D75",
    "H75",
    "D79",
}
REPLY_FIELDS = {
    "F7",
    "C17",
    "F17",
    "J17",
    "O17",
    "K22",
    "K29",
    "D27",
    "D74",
    "C70",
    "S70",
    "S71",
    "S72",
    "S73",
    "S81",
    "S82",
    "S83",
    "D58",
    "C42",
}
SITES = (22, 23, 25, 26, 29, 30, 32, 33)
USED_CELLS = (
    REQUEST_FIELDS
    | REPLY_FIELDS
    | {f"{c}{n}" for n in SITES for c in "KLNPR"}
    | {
        f"{c}{n}"
        for n in (45, 46, 47, 48, 49, 50, 54, 56, 57, 66, 67, 68, 69, 70, 71, 77, 78)
        for c in "DEFGHIJKLMNOPQ"
    }
)
XML = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def cells(data):
    """Restricted first-sheet projection. Parse cached values, including rich strings."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
        ss = ["".join(node.text or "" for node in s.iter(XML + "t")) for s in xml]
        doc = ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml"))
        result = {}
        for c in doc.iter(XML + "c"):
            ref = c.get("r")
            if ref not in USED_CELLS:
                continue
            v = c.findtext(XML + "v")
            if v is None or not v.strip():
                continue
            if c.get("t") == "s":
                v = ss[int(v)]
            result[ref] = clean(v)
    return result


def same_amount(a, b):
    """Allow single-precision rounding in the later transcription."""
    return a is not None and b is not None and math.isclose(a, b, rel_tol=2e-7, abs_tol=0.001)


def intervals(data, cols, row):
    return tuple((number(data.get(f"{c}{row}")), number(data.get(f"{c}{row + 1}"))) for c in cols)


def chemistry(data, buyer):
    """The same 13 + 11 named elements appear on both forms."""
    start = 66 if buyer else 45
    first, second = ("DEFGHIJKLMNOP", "DEFGHIJKLMN") if buyer else ("EFGHIJKLMNOPQ", "EFGHIJKLMNO")
    keys = tuple(
        data.get(f"{c}{r}") for r, cols in ((start, first), (start + 3, second)) for c in cols
    )
    if keys[:1] != ("ALUMINUM",) or keys[4] != "CARBON" or keys[-1] != "ZIRCONIUM":
        raise ValueError("Unrecognized chemistry layout")
    return intervals(data, first, start + 1) + intervals(data, second, start + 4)


def dimensions(data, buyer):
    # Thickness, length, width (mm).
    return intervals(data, "DGH", 77) if buyer else intervals(data, "EHI", 56)


def compare(x, y, chemistry=True):
    """Only the reported intervals. Missing axes cannot certify feasibility."""
    known = 0
    exact = True
    nesting = True
    invalid = False
    tol = 1e-10
    if len(x) != len(y) or not len(x):
        raise ValueError("Incompatible specifications")
    for (a, b), (c, d) in zip(x, y, strict=True):
        if None in (a, b, c, d):
            continue
        if b < a or d < c or (chemistry and max(b, d) > 1):
            invalid = True
            continue
        known += 1
        if max(a, c) > min(b, d) + tol:
            return "disjoint"
        exact &= abs(a - c) < tol and abs(b - d) < tol
        nesting &= c <= a + tol and d >= b - tol
    if invalid:
        return "invalid"
    if known < len(x):
        return "partial" if known else "absent"
    if exact:
        return "same"
    return "covers" if nesting else "overlap"


@dataclass(frozen=True, slots=True)
class Need:
    code: str
    kg: float | None
    past: float | None
    unavailable: float | None
    lead: float | None
    shipments: float | None
    slab: str
    chem: tuple
    dims: tuple
    manufacture: float | None = None
    ocean: float | None = None
    dimension_note: str = ""
    reason: str = ""
    explanation: str = ""
    other_axes: tuple = ()


@dataclass(frozen=True, slots=True)
class Offer:
    ref: int | None
    code: str
    kg: float | None
    current: str
    similar: str
    share: float | None
    ship: float | None
    make: float | None
    transit: float | None
    history: str
    tested: str
    finished: bool
    substitute: bool
    proprietary: bool
    plants: tuple
    named: tuple
    chem: tuple
    dims: tuple
    capability_note: str = ""
    dravosburg: bool = False
    other_axes: tuple = ()


def decode_request(d):
    if "CONSUMPTION" not in d.get("C32", "") or "KILOGRAMS" not in d.get("J28", ""):
        raise ValueError("Unexpected historical demand fields")
    return Need(
        hts(d.get("O6")),
        number(d.get("N28")),
        number(d.get("P32")),
        number(d.get("P35")),
        number(d.get("P36")),
        number(d.get("P39")),
        yes_no(d.get("C58")),
        chemistry(d, True),
        dimensions(d, True),
        number(d.get("P37")),
        number(d.get("P38")),
        d.get("D79", ""),
        d.get("N33", ""),
        d.get("D34", ""),
        intervals(d, "EFIJKL", 77),
    )


def decode_objection(d):
    if "TIMELY" not in d.get("C70", "") or "IDENTIFICATION" not in d.get("C17", ""):
        raise ValueError("Unexpected historical supply fields")
    ref = re.search(r"(?:^|\b)2018-0006-(\d+)\s*$", d.get("F17", ""))
    pct = number(d.get("S70"))
    if pct is not None and pct > 1:
        pct = None
    txt = d.get("D74", "")
    plants = tuple(
        t
        for t, keywords in (
            ("gary", ("GARY",)),
            ("lakes", ("ECORSE", "GREAT LAKES")),
            ("valley", ("BRADDOCK", "EDGAR THOMSON")),
            ("granite", ("GRANITE CITY",)),
        )
        if any(k in d.get("D27", "") for k in keywords)
    )
    named = tuple(
        (
            d.get(f"L{j}", ""),
            d.get(f"N{j}", ""),
            number(d.get(f"P{j}")),
            number(d.get(f"R{j}")),
            number(d.get(f"K{j}")),
        )
        for j in SITES
    )
    return Offer(
        int(ref[1]) if ref else None,
        hts(d.get("J17")),
        number(d.get("O17")),
        yes_no(d.get("K22")),
        yes_no(d.get("K29")),
        pct,
        number(d.get("S71")),
        number(d.get("S72")),
        number(d.get("S73")),
        yes_no(d.get("S81")),
        yes_no(d.get("S82")),
        "FINISHED" in txt,
        "SUBSTITUT" in txt,
        "PROPRIETARY" in txt or "CONFIDENTIAL" in txt,
        plants,
        named,
        chemistry(d, False),
        dimensions(d, False),
        d.get("C42", ""),
        "DRAVOSBURG" in d.get("D27", ""),
        intervals(d, "FGJKLM", 56),
    )


def get_forms(book, source):
    docs = select(supply_records(book))
    replies = {c.doc for _, c in book.pairs() if c.seller in SELLERS}
    requests = {r.doc for r, _ in book.pairs() if r.code in SLAB_CODES}
    if requests & replies or set(docs) - (requests | replies):
        raise ValueError("Source selection inconsistent")
    needs, offers, availability = {}, {}, {}
    for doc, state, raw in unpack(source, docs):
        if state == "compound" and "EncryptedPackage".encode("utf-16le") in raw:
            state = "protected"
        availability[doc] = state
        if state != "zip":
            continue
        d = cells(raw)
        if doc in replies:
            offers[doc] = decode_objection(d)
        else:
            needs[doc] = decode_request(d)
    if not needs or not offers:
        raise ValueError("No native inputs")
    return needs, offers, availability


def compatible(req, native, reply):
    return (
        native is not None
        and reply is not None
        and reply.ref == req.doc
        and native.code == req.code == reply.code
        and bool(req.code)
        and same_amount(req.kg, native.kg)
        and same_amount(req.kg, reply.kg)
    )


def audit_forms(book, inputs):
    needs, offers, availability = inputs
    need_counts = Counter()
    for i, n in needs.items():
        req = book.requests[i]
        need_counts["hts_ok"] += n.code == req.code
        need_counts["kg_ok"] += same_amount(req.kg, n.kg)
        need_counts["past_reported"] += n.past is not None
        need_counts["shipment_count"] += bool(n.shipments)
        need_counts["lead"] += bool(n.lead)
        need_counts["slab_flag"] += n.slab == "YES"
    return {
        "attempts": len(availability),
        "retrieval": dict(Counter(availability.values())),
        "requests": len(needs),
        "objections": len(offers),
        "request_match": dict(need_counts),
    }
