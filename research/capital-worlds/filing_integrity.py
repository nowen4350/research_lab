"""Independent index path and PDF choice versus normal-appearance checks.

The forecasts use only the committed reader. These post-score diagnostics
neither alter the original claims nor attempt to render a whole document.
"""

import io
import tarfile
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from filing_download import LIMIT, public_id
from filing_forms import DOMESTIC, FOREIGN
from filing_inputs import LOCAL, checked
from filing_posts import DOCKET, Post, organization


def index_xml(root, n, records):
    """Read the value cells directly instead of using workbook formatting."""
    with ZipFile(checked(root, f"requests{n}.xlsx")) as archive:
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        strings = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
    text = ["".join(s.itertext()) for s in strings]
    seen = []
    for row in sheet.findall("{*}sheetData/{*}row"):
        num = int(row.get("r"))
        if num <= 13:
            continue
        cells = row.findall("{*}c")
        if (
            row.get("hidden")
            or [c.get("r") for c in cells] != [f"{k}{num}" for k in "ABCDEFGH"]
            or [c.get("t") for c in cells] != ["s", "s", "s", None, None, None, None, "s"]
        ):
            raise ValueError("Index structure changed")
        values = [c.findtext("{*}v") for c in cells]
        kind, doc, org, status = (text[int(values[j])] for j in (0, 1, 2, 7))
        code, serial = [Decimal(v) for v in values[3:5]]
        if (
            kind != "REQUEST"
            or not doc.startswith(DOCKET[n] + "-")
            or code != int(code)
            or serial != int(serial)
        ):
            raise ValueError("Unexpected request cells")
        day = date(1899, 12, 30) + timedelta(days=int(serial))
        seen.append(
            Post(int(doc.split("-")[-1]), organization(org), str(int(code)), day, status.strip())
        )
    if (
        not seen
        or sorted(seen, key=lambda p: (p.day, p.doc)) != records
        or sheet.findall(".//{*}f")
    ):
        raise ValueError("Independent XML reconstruction failed")
    return len(seen)


def displayed(operations):
    """Restrict to literal YES or NO in the appearance's PDF text operators."""
    parts = []
    for args, op in operations:
        if op in (b"Tj", b"'", b'"'):
            parts.append(args[-1])
        elif op == b"TJ":
            parts.extend(v for v in args[0] if isinstance(v, (str, bytes)))
    text = "".join(v.decode("latin-1") if isinstance(v, bytes) else str(v) for v in parts)
    return {"YES": 0, "NO": 1}.get("".join(text.replace(chr(0), "").upper().split()))


def check_pdf(data):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    from pypdf.generic import ContentStream

    reader = PdfReader(io.BytesIO(data))
    fields = reader.get_fields()
    defaults = []
    appearance = []
    for key in (DOMESTIC, FOREIGN):
        widget = fields[key].indirect_reference.get_object()
        raw = str(widget.get("/DV", "")).strip().upper()
        defaults.append("no" if raw in ("N", "NO") else ("other" if raw else "empty"))
        stream = widget.get("/AP", {}).get("/N")
        value = None
        if stream:
            try:
                value = displayed(ContentStream(stream.get_object(), reader).operations)
            except (PyPdfError, KeyError, IndexError, ValueError, TypeError, AttributeError):
                value = None
        appearance.append(value)
    return defaults, appearance


def classify(answers, data):
    defaults, appearance = check_pdf(data)
    expected = (answers.domestic, answers.third)
    conflicts = sum(a != b for a, b in zip(appearance, expected, strict=True) if a is not None)
    status = "conflict" if conflicts else "unknown" if None in appearance else "agree"
    group = defaults[0] if defaults[0] == defaults[1] else "mixed"
    return group, status, sum(a is not None for a in appearance), conflicts


def appearance_archive(root, name, n, rows, answers):
    selected = {
        public_id(n, r.post) + ".pdf": (r.post, a)
        for r, a in zip(rows, answers, strict=True)
        if r.initial and a.status == "linked"
    }
    if not selected:
        return []
    result = []
    with tarfile.open(Path(root) / LOCAL / (name + ".tar.xz"), "r|xz") as archive:
        for item in archive:
            if item.name in selected:
                post, answer = selected.pop(item.name)
                if not item.isfile() or not 0 < item.size <= LIMIT:
                    raise ValueError("Unexpected widget source")
                with archive.extractfile(item) as f:
                    checks = classify(answer, f.read())
                result.append((post, answer.outcome("neither"), *checks))
    if selected:
        raise ValueError("Missing linked form")
    return result


def report(rows, base):
    import numpy as np
    from filing_pool_score import joint, partitions
    from filing_reporting import exchangeable

    flag = Counter(status for _, _, _, status, _, _ in rows)
    defaults = Counter(key for _, _, key, _, _, _ in rows)
    out = {
        "n": len(rows),
        "status": dict(flag),
        "defaults": dict(defaults),
        "read_fields": sum(entry[-2] for entry in rows),
        "conflicts": sum(entry[-1] for entry in rows),
    }
    for key, subset in (
        ("confirmed", [r for r in rows if r[3] == "agree"]),
        ("no_default", [r for r in rows if r[2] == "no"]),
        ("empty_default", [r for r in rows if r[2] == "empty"]),
    ):
        y = np.asarray([r[1] for r in subset])
        groups = partitions(
            {"name": [r[0].name for r in subset], "code": [r[0].code for r in subset]}
        )
        out[key] = joint(y, groups, base, 1.0) if len(y) else {"n": 0}
    out["condition"] = exchangeable(
        np.array([r[1] for r in rows]),
        [r[0].name for r in rows],
        [r[0].code + "/" + r[2] for r in rows],
        base,
    )
    return out


def audit(root, samples, initial, extra, pool, raw):
    blank, printed = check_pdf(checked(root, "form.pdf").read_bytes())
    if blank != ["empty", "empty"] or printed != [None, None]:
        raise ValueError("Check blank form")
    fresh = appearance_archive(root, "remainder", 1, pool.selected, raw)
    base = pool.rates["neither"]
    audit_report = {"fresh": report(fresh, base)}
    for n in (1, 2):
        forms = appearance_archive(root, f"forms{n}", n, *initial[n])
        added = appearance_archive(root, f"replica{n}", n, *extra[n])
        audit_report[str(n)] = {
            "xml": index_xml(root, n, samples[n].records),
            "first": report(forms + added + (fresh if n == 1 else []), base),
        }
    return audit_report
