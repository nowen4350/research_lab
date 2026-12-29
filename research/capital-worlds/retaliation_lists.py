"""Read the national tariff schedules separately from dated score construction."""

import html
import json
import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader
from retaliation_data import CA, CN, PRIVATE, digest, sha, write
from retaliation_inputs import LOCAL, canada_table, verify
from tariff_inputs import china

DATES = {
    "feb": ("2025年第1号", "2025年2月10日", "15%", "10%"),
    "mar": ("2025年第2号", "2025年3月10日", "4月12日", "15%", "10%"),
    "apr": ("2025年第4号", "2025年4月10日", "34%"),
    "escalate": ("2025年第5号", "由34%提高至84%"),
    "april125": ("2025年第6号", "由84%提高至125%", "4月12日"),
    "may": ("2025年第7号", "5月14日", "由34%调整为10%", "90天", "24%"),
    "aug": ("2025年第8号", "8月12日", "90天", "24%"),
    "nov": ("2025年第9号", "11月10日", "停止实施", "2025年第2号"),
    "extended": ("2025年第10号", "11月10日", "一年", "24%"),
    "schedule": ("2025年1月1日", "P020250401585735921246.pdf"),
    "canada-tariff": ("2025-01-01", "01-99-2025-eng.pdf"),
    "canada-archive": ("January 1, 2025", "24-39"),
    "canada-order-feb": ("SOR/2025-15", "February 1, 2025"),
    "canada-order": ("SOR/2025-66", "low import dependence", "finished goods", "March 4"),
    "canada-march": ("March 4", "$30", "$155"),
    "canada-repeal": ("2025-181", "September 1", "The Order is repealed"),
}


def dates(path):
    for name, tokens in DATES.items():
        encoding = "latin1" if name.startswith("canada") else "utf8"
        body = html.unescape((path / f"{name}.html").read_text(encoding))
        flat = " ".join(body.split())
        for token in tokens:
            if token not in flat:
                raise ValueError("Wrong legal notice", name, token)


def cn_inventory(pages):
    items = [
        (int(n), c.replace(".", ""))
        for p in pages
        for n, c in re.findall(r"(?m)^ *(\d{1,4}) +(\d{4}\.\d{4})\b", p)
    ]
    if [n for n, _ in items] != list(range(1, 8961)):
        raise ValueError("China schedule numbering")
    return {k for _, k in items}


def ca_inventory(pages):
    # The same-chapter rule excludes references in chapter 99. A white-space boundary
    # avoids statistical suffixes and an unrelated 7144 reference in the notes.
    return {
        k.replace(".", "")
        for p in pages
        if (m := re.match(r"^ *(\d{2}) *- *\d+\n", p))
        for k in re.findall(r"(?<!\d)(\d{4}\.\d\d\.\d\d)(?=\s|$)", p)
        if k[:2] == m[1] and k[:2] < "98"
    }


def schedules(path, private=PRIVATE):
    """Cache only after validating the sources. Cache hashes are independent of outcome tags."""
    files = [path / "schedule.pdf", path / "canada-schedule.pdf"]
    key = digest([sha(Path(__file__)), *(sha(f) for f in files)])
    output = private / key / "schedules.json"
    receipt = output.with_suffix(".sha256")
    if receipt.is_file():
        if receipt.read_text() != sha(output):
            raise ValueError("Schedule cache changed")
        cn, ca = map(set, json.loads(output.read_bytes()))
    else:
        cn, ca = (
            func(page.extract_text() for page in PdfReader(f).pages)
            for f, func in zip(files, (cn_inventory, ca_inventory), strict=True)
        )
        write(output, [sorted(cn), sorted(ca)])
        receipt.write_text(sha(output))
    groups = {k[:6] for k in cn}
    if (len(cn), len(ca), len(groups)) != (8960, 7265, 5612) or {k[:6] for k in ca} != groups:
        raise ValueError("Inconsistent national schedules")
    return {CN: cn, CA: ca}


def canada(path):
    def order(f, expected):
        raw = (path / f).read_text("latin1")
        codes = re.findall(r"<li>\s*(\d{4}\.\d\d\.\d\d)\s*</li>", raw)
        if len(set(codes)) != len(codes) or len(codes) != expected:
            raise ValueError("Canadian order count")
        return {c.replace(".", "") for c in codes if c[:2] < "98"}

    terms = order("canada-order.html", 1270)
    if not (
        terms
        == order("canada-order-feb.html", 1256)
        == canada_table(path / "canada.html")
        == canada_table(path / "canada-feb.html")
    ):
        raise ValueError("Canadian publications disagree")
    return terms


def classify_orders(schedule, choices):
    if not choices or not choices <= schedule:
        raise ValueError("Missing or out-of-schedule choices")
    all_lines = Counter(k[:6] for k in schedule)
    listed = Counter(k[:6] for k in choices)
    return {
        k: {"lines": n, "listed": listed[k], "all": n == listed[k]}
        for k, n in sorted(all_lines.items())
    }


def orders(root, private=PRIVATE):
    """The two dates in China have no overlapping HS6. A partial heading is marked explicitly."""
    verify(root, "policy")
    path = root / LOCAL
    dates(path)
    schedules_by_buyer = schedules(path, private)
    by_rate = {
        label: china(path / (label + ".pdf"), n)
        for label, n in (("feb10", 72), ("feb15", 8), ("mar10", 711), ("mar15", 29))
    }
    cases = {d: by_rate[d + "10"] | by_rate[d + "15"] for d in ("feb", "mar")}
    if len(cases["feb"] | cases["mar"]) != 820:
        raise ValueError("Repeated Chinese item")
    if {k[:6] for k in cases["feb"]} & {k[:6] for k in cases["mar"]}:
        raise ValueError("Common Chinese heading")
    cases["both"] = cases["feb"] | cases["mar"]
    cases["canada"] = canada(path)
    mapped = {
        k: classify_orders(schedules_by_buyer[CA if k == "canada" else CN], terms)
        for k, terms in cases.items()
    }
    return mapped, by_rate
