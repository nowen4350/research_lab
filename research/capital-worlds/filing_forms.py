"""Strict native form linkage. Never use names, purchase amounts or free text."""

import hashlib
import io
import json
import logging
import re
import tarfile
from dataclasses import dataclass
from pathlib import Path

from filing_download import ENDPOINT, LIMIT, pilot, public_id, select
from filing_inputs import HERE, LOCAL, checked, sha

DOMESTIC = "Dom Avail"
FOREIGN = "Global Avail"
CODE = "HTS 10 Digit"
ANSWER = {"N": 1, "NO": 1, "Y": 0, "YES": 0}
TARGETS = ("neither", "third", "domestic")


@dataclass(frozen=True)
class Response:
    doc: int
    status: str
    domestic: int | None = None
    third: int | None = None

    def outcome(self, target):
        if self.domestic is None or self.third is None:
            raise ValueError("No usable pair of responses")
        if target == "neither":
            return self.domestic * self.third
        if target == "third":
            return self.third
        if target == "domestic":
            return self.domestic
        raise ValueError("Unknown answer")


def source(n):
    return HERE / f"filing-forms{n}.json"


def receipt(n):
    info = json.loads(source(n).read_text())
    if (
        info["endpoint"] != ENDPOINT
        or info["name"] != f"forms{n}.tar.xz"
        or not re.fullmatch(r"[0-9a-f]{64}", info["sha256"])
        or info["bytes"] <= 0
    ):
        raise ValueError("Invalid archive receipt")
    return info


def form_pins():
    return {str(LOCAL / receipt(n)["name"]): receipt(n)["sha256"] for n in (1, 2)}


def choice(field):
    options = field.get("/Opt") or []
    pairs = [
        tuple(str(s).strip().upper() for s in pair) for pair in options if isinstance(pair, list)
    ]
    if field.get("/FT") != "/Ch" or set(pairs) != {("Y", "YES"), ("N", "NO")}:
        return None
    return ANSWER.get(str(field.get("/V", "")).strip().upper())


def check_form(root):
    from pypdf import PdfReader

    doc = PdfReader(checked(root, "form.pdf"))
    fields = doc.get_fields()
    if len(doc.pages) != 3 or fields[CODE].get("/FT") != "/Tx":
        raise ValueError("Wrong official form")
    text = " ".join(doc.pages[1].extract_text().split())
    if (
        "available from sources in the United States" not in text
        or "in third countries" not in text
    ):
        raise ValueError("Availability questions missing")
    for key in (DOMESTIC, FOREIGN):
        for raw, answer in ANSWER.items():
            if choice({**fields[key], "/V": raw}) != answer:
                raise ValueError("Check choice encoding")


def answer(post, fields):
    if not fields or not {DOMESTIC, FOREIGN}.issubset(fields):
        return Response(post.doc, "no_fields")
    if any(
        re.fullmatch(re.escape(k) + r"[._]\d+", name)
        for k in (DOMESTIC, FOREIGN, CODE)
        for name in fields
    ):
        return Response(post.doc, "multiple")
    us, third = (choice(fields[k]) for k in (DOMESTIC, FOREIGN))
    if us is None or third is None:
        return Response(post.doc, "incomplete")
    value = str(fields.get(CODE, {}).get("/V", ""))
    code = re.sub(r"[.\s-]", "", value)
    exact = bool(re.fullmatch("[0-9]{10}", code)) and code == post.code
    return Response(post.doc, "linked" if exact else "code", us, third)


def extract(post, data):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            return Response(post.doc, "encrypted")
        fields = reader.get_fields()
    except (PyPdfError, ValueError, TypeError, KeyError, IndexError, RecursionError):
        return Response(post.doc, "read_error")
    return answer(post, fields)


def part(archive, expected, limit):
    item = archive.next()
    if not item or item.name != expected or not item.isfile() or not 0 < item.size <= limit:
        raise ValueError("Bundle structure")
    with archive.extractfile(item) as fp:
        return fp.read()


def decode_archive(archive, n, selected):
    receipts = json.loads(part(archive, "receipts.json", 1_000_000))
    if not selected or [v["id"] for v in receipts] != [public_id(n, r.post) for r in selected]:
        raise ValueError("Archive selection mismatch")
    answers = []
    for row, info in zip(selected, receipts, strict=True):
        status = info["status"]
        if status != "pdf":
            if status not in {"oversize", "not_pdf", "network"} and not re.fullmatch(
                r"http_\d+", status
            ):
                raise ValueError("Unknown retrieval status")
            answers.append(Response(row.post.doc, status))
            continue
        data = part(archive, info["id"] + ".pdf", LIMIT)
        if len(data) != info["bytes"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise ValueError("Altered application")
        answers.append(extract(row.post, data))
    if archive.next() is not None:
        raise ValueError("Unexpected extra application")
    return answers


def selection(root, n, rows):
    return select(n, rows, pilot(root, n))


def read_forms(root, n, selected):
    info = receipt(n)
    path = Path(root) / LOCAL / info["name"]
    if (
        path.stat().st_size != info["bytes"]
        or sha(path) != info["sha256"]
        or info["documents"] != len(selected)
    ):
        raise ValueError("Form collection changed")
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    check_form(root)
    with tarfile.open(path, mode="r|xz") as archive:
        return decode_archive(archive, n, selected)
