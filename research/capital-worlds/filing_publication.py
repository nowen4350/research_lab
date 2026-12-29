"""Reconcile the index with the initial grant notices at the resolution available.

Keep numbered initial entries distinct from rewrites. A statistical suffix is
often only a necessary condition for coverage. This is not a tariff lookup.
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from filing_inputs import HERE, LOCAL, checked, pages, sha

NOTICE = HERE / "filing-notices.json"
# Numbered grants, full statistical numbers, requests reported covered. Some totals approximate.
BATCH = {
    "1a": (31, 7, 1000),
    "1b": (33, 3, 87),
    "1c": (21, 0, 348),
    "1d": (40, 5, 515),
    "1e": (89, 1, 464),
    "1f": (110, 0, 362),
    "1g": (310, 0, 724),
    "1h": (92, 0, 129),
    "1i": (1, 1, None),
    "1j": (4, 0, None),
    "2a": (69, 0, 292),
    "2b": (89, 0, 400),
    "2c": (111, 0, 382),
    "2d": (1, 0, None),
    "2e": (1, 0, None),
}
INSPECTION = {"1g": "2019-20441", "1h": "2019-21420", "2b": "2019-20440", "2c": "2019-21419"}
DOTTED = r"\b\d{4}\.\d\d\.\d{4}\b"


def notice_pins():
    docs = json.loads(NOTICE.read_text())["documents"]
    if set(docs) != {f"inspection{k}.pdf" for k in INSPECTION}:
        raise ValueError("Inspection documents changed")
    return {str(LOCAL / k): v["sha256"] for k, v in docs.items()}


def normalized(text):
    return " ".join(text.split()).replace("–", "-")


def official(root, stem):
    return normalized(" ".join(pages(root, stem)))


def require_phrases(text, *phrases):
    if not all(phrase in text for phrase in phrases):
        raise ValueError(f"Check primary text: {[p for p in phrases if p not in text]}")


def rules(root):
    import openpyxl

    china = "".join(official(root, "china").split())
    require_phrases(
        china, "申请主体填报信息仅限于对美加征关税商品排除工作使用", "不予受理", "公布排除清单"
    )
    require_phrases(official(root, "form"), "2017 Value", "2017 Quantity", "in third countries")
    for n, deadline in ((1, "October 9, 2018"), (2, "December 18, 2018")):
        require_phrases(
            official(root, f"process{n}"),
            deadline,
            "only from China",
            "severe economic harm",
            "administer the exclusion",
            "apply retroactively",
        )
        require_phrases(
            official(root, f"faq{n}"),
            deadline,
            "trade associations",
            "the same product",
            "will not be tied",
        )
        wb = openpyxl.load_workbook(
            checked(root, f"requests{n}.xlsx"), read_only=True, data_only=True
        )
        try:
            notes = " ".join(
                r[2] for r in wb.active.iter_rows(min_row=5, max_row=11, values_only=True)
            )
            require_phrases(
                normalized(notes),
                "must be resubmitted",
                "Customs and Border Protection",
                "granted and published",
                "governed by the HTSUS language",
                "Letter to the requestor",
            )
        finally:
            wb.close()


def inspection(root, key, original):
    from pypdf import PdfReader

    name = f"inspection{key}.pdf"
    path = Path(root) / LOCAL / name
    meta = json.loads(NOTICE.read_text())["documents"][name]
    if sha(path) != meta["sha256"] or path.stat().st_size != meta["bytes"]:
        raise ValueError("Public inspection PDF changed")
    copy = normalized(" ".join(page.extract_text() for page in PdfReader(path).pages))
    for text in (original, copy):
        require_phrases(text, "FR Doc. " + INSPECTION[key])
        headline(key, text)
    return copy


def headline(key, text):
    count, full, covered = BATCH[key]
    require_phrases(text, "available for any product")
    if key == "1a":
        require_phrases(text, "subheadings cover 918 separate requests")
    if covered is not None:
        require_phrases(
            text,
            f"{count - full} specially prepared product descriptions",
            f"{covered:,} separate exclusion requests",
        )
    if key == "2e":
        require_phrases(text, "previously was published", "85 FR 7816", "July 16, 2020")


def roman(j):
    return "x" * (j // 10) + ("", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix")[j % 10]


def entries(key, text):
    count, full, covered = BATCH[key]
    # Three spaces inside codes and a parenthetical wire gauge in 84 FR 52553.
    text = text.replace("8413.81. 0040", "8413.81.0040").replace("8501.31. 5000", "8501.31.5000")
    text = text.replace("8481.1 0.0090", "8481.10.0090").replace(
        "twenty (20) gauge", "twenty gauge"
    )
    if covered is not None:
        block = text.split("enumerated statistical reporting numbers:", 1)[1].split(
            "3. by amending"
        )[0]
        first = 1
    else:
        first = {"1i": 93, "1j": 94, "2d": 112, "2e": 113}[key]
        block = text.split(f"after exclusion ({first - 1}):", 1)[1].split("B. Effective", 1)[0]
        if key in {"2d", "2e"}:
            block = block.replace(f"{first}. ", f"({first}) ", 1)
    matches = list(re.finditer(r"\(\s*(\d{1,3}|[ivxl]+)\s*\)", block))
    markers = [roman(j) if key == "1a" else str(j) for j in range(first, first + count)]
    if [match[1] for match in matches] != markers:
        raise ValueError(f"Number sequence changed: {key}")
    parsed = []
    for j, match in enumerate(matches):
        end = matches[j + 1].start() if j + 1 < len(matches) else len(block)
        part = block[match.end() : end].strip()
        # An explicit exception in the description is not another eligible code.
        if key == "2c" and match[1] == "51":
            phrase = "(other than generators of statistical reporting number 8501.64.0021)"
            require_phrases(part, phrase)
            part = part.replace(phrase, "")
        codes = [c.replace(".", "") for c in re.findall(DOTTED, part)]
        multiple = (key, match[1]) in {
            ("1b", "6"),
            ("1b", "7"),
            ("1g", "74"),
            ("1g", "75"),
            ("1j", "95"),
            ("2b", "80"),
            ("2b", "86"),
        }
        whole = re.match(DOTTED, part) is not None
        if len(codes) != 1 + int(multiple) or whole != (j < full):
            raise ValueError(f"Check scope: {key} item {match[1]}, {len(codes)} suffixes")
        parsed.append((whole, tuple(codes)))
    return parsed


def notices(root):
    parsed = {}
    for key in BATCH:
        text = official(root, "grant" + key)
        headline(key, text)
        if key in INSPECTION:
            text = inspection(root, key, text)
        parsed[key] = entries(key, text)
    if parsed["1j"][-1] != parsed["2e"][0]:
        raise ValueError("Cross-list republication")
    for key in ("1", "2a", "2b"):
        require_phrases(official(root, "amend" + key), "deleting", "inserting")
    for n, key in ((1, "1h"), (2, "2c")):
        # The linked searchable lists are alternate copies of two batches.
        if entries(key, official(root, f"search{n}")) != parsed[key]:
            raise ValueError("Searchable October annex changed")
    return parsed


def scope(rows, menu, articles):
    full = {c for whole, group in articles if whole for c in group}
    covered = {c for _, group in articles for c in group}
    eligible = {m.code for m in menu}
    winners = defaultdict(set)
    pairs = defaultdict(list)
    for row in rows:
        post = row.post
        if post.label:
            winners[post.code].add(post.name)
        pairs[post.pair].append(post.label)
    granted = set(winners)
    losing = [(name, c) for (name, c), status in pairs.items() if not any(status)]
    denied = [row.post for row in rows if not row.post.label]

    def overlap(population):
        both = [c for name, c in population if winners.get(c, set()) - {name}]
        return {
            "n": len(population),
            "other": len(both),
            "full": sum(c in full for c in both),
            "any": sum(c in covered for c in both),
        }

    return {
        "entries": len(articles),
        "whole_entries": sum(whole for whole, _ in articles),
        "suffixes": len(covered),
        "eligible_suffixes": len(covered & eligible),
        "blanket_suffixes": len(full),
        "index_winning_suffixes": len(granted),
        "intersection": len(granted & covered),
        "publication_only": len((covered & eligible) - granted),
        "winner_no_literal_match": sum(r.post.label and r.post.code not in covered for r in rows),
        "full_docs": sum(r.post.code in full for r in rows),
        "full_grants": sum(r.post.label and r.post.code in full for r in rows),
        "full_names": sum(len(winners.get(c, set())) for c in full),
        "denied": overlap([p.pair for p in denied]),
        "no_grant_pairs": overlap(losing),
        "winning_multi_name": sum(len(v) > 1 for v in winners.values()),
    }


def publication(root, samples, parsed):
    rules(root)
    from filing_metrics import score

    result = {}
    for n, sample in samples.items():
        batches = [k for k in parsed if k.startswith(str(n))]
        citations = [BATCH[k][-1] for k in batches if BATCH[k][-1] is not None]
        all_entries = [entry for k in batches for entry in parsed[k]]
        by_date = [entry for k in batches[:-1] for entry in parsed[k]]
        later = batches[-1]
        removed = Counter(all_entries) - Counter(by_date)
        if sum(removed.values()) != BATCH[later][0]:
            raise ValueError("Snapshot cutoff")
        literal = {c for _, codes in by_date for c in codes}
        cross = {m.code for i, alternative in samples.items() if i != n for m in alternative.menu}
        models = {k: sample.products["any"][k] for k in ("game", "mixture", "full", "activity")}
        result[str(n)] = {
            "batches": len(batches),
            "reporting_batches": len(citations),
            "approx_requests_reported": sum(citations),
            "snapshot": scope(sample.rows, sample.menu, by_date),
            "all": scope(sample.rows, sample.menu, all_entries),
            "other_list_suffix": sum(r.code in cross for r in sample.records),
            "literal_forecast": score([int(m.code in literal) for m in sample.menu], models),
        }
    return result
