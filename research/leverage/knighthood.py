"""Recount the Bury fees and distinguish service expenses from a royal release."""

import argparse
import re
from pathlib import Path

from data.evidence import Text, archived, normalized, read

HERE = Path(__file__).resolve().parent
RECORD = HERE / "knighthood.json"
SOURCES = HERE / "knighthood-files.json"
CASES = {"arms", "defiance", "dues", "call", "holdings", "market", "marshal"}


def visible(raw):
    parser = Text()
    parser.feed(raw)
    parser.close()
    return normalized(" ".join(parser.parts)).replace("\u00ad", "-")


def quarters(row):
    """Count each grant once. Material after the colon itemizes that grant."""
    units = {"one fourth part of a": 1, "half a": 2, "one": 4, "two": 8, "three": 12, "five": 20}
    amounts = re.findall(
        r"\b(one fourth part of a|half a|one|two|three|five) "
        r"knight(?:'s fee|s' fees)( and a half)?",
        row.partition(":")[0],
    )
    if not amounts:
        raise ValueError("Unreadable fee entry")
    return sum(units[n] + (2 if extra else 0) for n, extra in amounts)


def fees(raw):
    # Clarke pp. 184–85. Halsted has two grants in one paragraph.
    start = raw.index('id="page_184"')
    end = raw.index("<p>The total", start)
    return [quarters(visible(p)) for p in re.findall(r"<p>(.*?)</p>", raw[start:end], re.S)]


def service(text):
    """Read the terms in Jane's service chapter, including who received each payment."""
    start = text.index("as to service across the sea ad 1198")
    end = text.index("how the abbot took charge of the cellar", start)
    chapter = text[start:end]
    words = {"two": 2, "four": 4, "thirty-six": 36, "forty": 40, "a hundred": 100}

    def number(pattern):
        hits = re.findall(pattern, chapter)
        if len(hits) != 1 or hits[0] not in words:
            raise ValueError(f"Review payment or service terms at {pattern}")
        return words[hits[0]]

    return {
        "knights_required": number(r"sending of (\w+) knights"),
        "knights_hired": number(r"offered him (\w+) mercenary knights"),
        "expense_marks_total": number(r"abbot gave them ([\w-]+) marks"),
        "days_covered": number(r"their expenses for (\w+) days"),
        "release_pounds_for_service_beyond_term": number(r"gave (a \w+) pounds to the king"),
        "agreed_marks_per_fee": number(r"offered their lord (\w+) marks from each fee"),
    }


def verify(root, documents, cases):
    count = terms_checked = 0
    for key, doc in documents.items():
        path = archived(root, key, doc)
        raw = path.read_text(encoding=doc.get("encoding", "utf-8"))
        text = visible(raw)
        for marker in doc["checks"]:
            if not marker.strip() or normalized(marker) not in text:
                raise ValueError(f"Missing passage in {key}: {marker}")
            count += 1
        if key == "jocelin" and fees(raw) != cases["holdings"]["quarter_fees_in_order"]:
            raise ValueError("Review the holdings in order, including fractional grants")
        if key == "fordham":
            for field, value in service(text).items():
                if cases["call"][field] != value:
                    raise ValueError(f"Wrong service term: {field}")
                terms_checked += 1
    return count, terms_checked


def results(cases):
    call, holdings = cases["call"], cases["holdings"]
    rows = holdings["quarter_fees_in_order"]
    total = sum(rows) / 4
    if (
        not rows
        or any(type(n) is not int or n <= 0 for n in rows)
        or total != holdings["printed_fees"]
    ):
        raise ValueError("Fee list disagrees with the printed total")
    if (
        call["recovered_total"] is not None
        or holdings["persons_serving"] is not None
        or cases["market"]["actual_return"] is not None
    ):
        raise ValueError("No receipt, attendance roll or proof of return")
    hired = call["knights_hired"]
    return {
        "fee_entries": len(rows),
        "fees": total,
        "covered_person_days": hired * call["days_covered"],
        "mean_expense_marks_per_hire": call["expense_marks_total"] / hired if hired else None,
        "call_met_despite_objection": (
            call["tenants_contested_overseas_service"]
            and 0 < hired == call["knights_required"]
            and call["hired_by"] == "Abbot Samson"
            and call["accepted_and_directed_by"] == "Richard I"
        ),
    }


def check(record, documents):
    cases = record["cases"]
    if set(cases) != CASES or any(not c["date"] or not c["sources"] for c in cases.values()):
        raise ValueError("Expected seven dated, sourced records")
    cited = {key for case in cases.values() for key in case["sources"]}
    if (
        cited != documents.keys()
        or not {"jocelin", "fordham"} <= cited
        or any(not doc["checks"] for doc in documents.values())
    ):
        raise ValueError("Unmatched source or missing checks")
    out = results(cases)
    if out != record["results"]:
        raise ValueError("Recheck the count, costs and royal acceptance")
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, help="Private input root, e.g. .local")
    args = cli.parse_args()
    record, ledger = read(RECORD), read(SOURCES)
    docs = ledger["documents"]
    out = check(record, docs)
    print(f"{len(record['cases'])} records", out)
    if args.root:
        count, terms = verify(args.root / ledger["directory"], docs, record["cases"])
        print(
            f"{len(docs)} files, {count} passages, {out['fee_entries']} entries, "
            f"{terms} service terms"
        )


if __name__ == "__main__":
    main()
