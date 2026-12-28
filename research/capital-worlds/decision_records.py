"""Reconstruct 1967 hotline clocks. Search the archived volumes and PDFs."""

import argparse
import hashlib
import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from pypdf import PdfReader

from data.evidence import Text, anchors, archived, html_text, normalized, read

HERE = Path(__file__).parent
REG = HERE / "decision-inputs.json"
OUT = HERE / "decision-results.json"
JUNE = "frus1964-68v19"
# Analyst-coded substantive links. See the reading notes, especially 157 and 212.
PAIRS = {156: 159, 173: 175, 182: 183, 188: 193, 209: 213, 216: 220, 243: 246, 247: 252, 254: 255}
CLOCK = r"([0-9]{1,2})(?::([0-9]{2}))? ([ap])\. *m\."


def time(text, pattern):
    captures = re.findall(pattern + " at " + CLOCK, text, flags=re.I)
    if len(captures) > 1:
        raise ValueError(f"Ambiguous time for {pattern}")
    if not captures:
        return None
    hh, mm, ap = captures[0]
    if not 1 <= int(hh) <= 12 or int(mm or 0) > 59:
        raise ValueError("Bad clock time")
    return (int(hh) % 12 + 12 * (ap.lower() == "p")) * 60 + int(mm or 0)


@dataclass(frozen=True)
class Message:
    doc: int
    day: int
    sender: str
    sent: int
    arrived: int | None
    sight: int | None = None
    president: int | None = None
    final: int | None = None
    approved: int | None = None

    def check(self):
        if self.sender not in ("US", "USSR") or self.sent is None:
            raise ValueError("Missing sender or time")
        if self.sender == "USSR":
            if None in (self.arrived, self.sight, self.president) or self.approved is not None:
                raise ValueError("Incomplete incoming record")
            # The final translation can precede or follow presidential receipt.
            if self.final is not None and not self.arrived <= self.final < 1440:
                raise ValueError("Final translation outside message day")
            order = [self.sent, self.arrived, self.sight, self.president]
        else:
            if any(t is not None for t in (self.sight, self.president, self.final)):
                raise ValueError("Incoming stages on outgoing record")
            order = [self.approved, self.sent, self.arrived]
        seen = [v for v in order if v is not None]
        if seen != sorted(seen) or seen[0] < 0 or seen[-1] >= 1440:
            raise ValueError(f"Nonmonotone clocks {self.doc}")


def parse_message(doc, body):
    heading, mark, source = body.partition("Source: Johnson Library")
    if not mark or "Molink" not in source:
        return None
    incoming = "Message From Premier Kosygin to President Johnson" in heading
    if not incoming and not re.search(
        "Message From (?:the White House|President Johnson) to Premier Kosygin", heading
    ):
        raise ValueError(f"Unclassified sender in {doc}")
    us = r"U\.?S\.? Molink"
    sov = "Soviet Molink"
    tx, rx = (sov, us) if incoming else (us, sov)
    day = int(re.search(r"June (\d+), 1967", heading)[1])
    m = Message(
        doc,
        day,
        "USSR" if incoming else "US",
        time(source, "transmitted by " + tx),
        time(source, "received by " + rx),
        time(source, "sight translation was made"),
        time(source, "received by the President"),
        time(source, "final,? official translation was provided"),
        time(source, "approved by the President"),
    )
    m.check()
    return m


def records(path):
    with ZipFile(path) as z:
        for name in z.namelist():
            match = re.fullmatch(r"OEBPS/d([0-9]+)\.html", name)
            if not match:
                continue
            html = z.read(name).decode()
            if "<body>" not in html or 'class="document"' not in html:
                raise ValueError(f"Missing document in {name}")
            page = Text()
            page.feed(html.partition("<body>")[2])
            page.close()
            body = " ".join(" ".join(page.parts).split())
            if not body:
                raise ValueError(name)
            yield int(match[1]), body


def ready_shift(task, other, cut):
    """ResearchLab.DeliveryWindow.ready_shift with nonnegative minutes."""
    if min(task, other, cut) < 0 or cut > task:
        raise ValueError("Invalid shift")
    return min(cut, max(0, task - other))


def evaluate(messages):
    by_id = {m.doc: m for m in messages}
    if len(by_id) != len(messages) or set(by_id) != set(PAIRS) | set(PAIRS.values()) | {157, 212}:
        raise ValueError("Changed episode coverage")
    for m in messages:
        m.check()
    rows = []
    for original, reply in PAIRS.items():
        a, b = by_id[original], by_id[reply]
        if (
            (a.sender, b.sender) != ("USSR", "US")
            or a.day != b.day
            or b.approved is None
            or b.approved < a.president
        ):
            raise ValueError(f"Invalid substantive link for {original}")
        first = min(
            (m for m in messages if m.sender == "US" and m.day == a.day and m.sent >= a.president),
            key=lambda m: m.sent,
        )
        translation = a.sight - a.arrived
        rows.append(
            dict(
                incoming=original,
                reply=reply,
                next_outgoing=first.doc,
                transit=a.arrived - a.sent,
                sight=translation,
                handoff=a.president - a.sight,
                to_president=a.president - a.sent,
                to_approval=b.approved - a.president,
                to_dispatch=b.sent - b.approved,
                total=b.sent - a.sent,
                naive_gap=b.sent - first.sent,
                president_before_final=None if a.final is None else a.final - a.president,
                sent_before_final=None if a.final is None else a.final - b.sent,
                translation_ceiling=ready_shift(translation, 0, translation),
                parallel_example=ready_shift(translation, 5, translation),
            )
        )

    def series(key):
        return [r[key] for r in rows if r[key] is not None]

    metrics = {
        k: median(series(k))
        for k in (
            "transit",
            "sight",
            "handoff",
            "to_president",
            "to_approval",
            "to_dispatch",
            "total",
            "president_before_final",
        )
    }
    return dict(
        pairs=rows,
        median_minutes=metrics,
        with_final=len(series("president_before_final")),
        received_early=sum(x > 0 for x in series("president_before_final")),
        dispatched_early=sum(x > 0 for x in series("sent_before_final")),
        changed_pairs=sum(x > 0 for x in series("naive_gap")),
        next_message_total=sum(series("total")) - sum(series("naive_gap")),
        max_one_saving=max(series("translation_ceiling")),
        decisions_minutes=sum(series("to_approval")),
        total_minutes=sum(series("total")),
        translation_ceiling=sum(series("translation_ceiling")),
        parallel_example=sum(series("parallel_example")),
    )


def review(root, ledger, query=None, limit=8):
    counts = {}
    found = []
    messages = []
    hits = 0
    for name, item in ledger.items():
        key = Path(name).stem
        path = root / "decision-records/v1" / name
        if item["format"] != "epub":
            source = archived(path.parent, key, item)
            if query is None:
                anchors(source, item)
            elif item["format"] == "pdf":
                for page_no, page in enumerate(PdfReader(source).pages, 1):
                    if normalized(query) in normalized(page.extract_text()):
                        hits += 1
                        if len(found) < limit:
                            found.append(item["url"] + f"#page={page_no}")
            elif normalized(query) in normalized(html_text(source)):
                hits += 1
                if len(found) < limit:
                    found.append(item["url"])
            continue
        with path.open("rb") as fh:
            if (
                path.stat().st_size != item["bytes"]
                or hashlib.file_digest(fh, "sha256").hexdigest() != item["sha256"]
            ):
                raise ValueError(f"Changed {name}")
        seen = set()
        markers = {m["doc"]: m["text"] for m in item["checks"]}
        for doc, body in records(path):
            if doc in seen:
                raise ValueError(f"Repeated number in {name}")
            seen.add(doc)
            if doc in markers and normalized(markers[doc]) not in normalized(body):
                raise ValueError(f"Check {key} document {doc}")
            if query and normalized(query) in normalized(body):
                hits += 1
                if len(found) < limit:
                    found.append(f"https://history.state.gov/historicaldocuments/{key}/d{doc}")
            if key == JUNE and 149 <= doc <= 262:
                msg = parse_message(doc, body)
                if msg:
                    messages.append(msg)
        if seen != set(range(1, item["records"] + 1)) or not markers.keys() <= seen:
            raise ValueError(f"Check coverage of {name}")
        counts[key] = len(seen)
    if query is not None:
        print(f"{hits} matching records or pages with notes. Showing {len(found)}")
        print("\n".join(found))
    return counts, sorted(messages, key=lambda x: x.doc)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--find")
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if (args.find is not None or args.write) and not args.root:
        ap.error("--find and --write require --root")
    if args.limit < 1 or (args.find is not None and (not args.find.strip() or args.write)):
        ap.error("Use a positive limit and a nonempty search without --write")
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    ledger = read(REG)["documents"]
    volumes = {Path(n).stem: v["records"] for n, v in ledger.items() if v["format"] == "epub"}
    if len(volumes) != 7 or len(ledger) != 16:
        raise ValueError("Changed archive scope")
    if args.root:
        counts, messages = review(args.root, ledger, args.find, args.limit)
        if args.find is not None:
            return
        if counts != volumes:
            raise ValueError("Different corpus")
        print(f"{len(ledger)} sources, {sum(len(d['checks']) for d in ledger.values())} markers")
    else:
        messages = [Message(**m) for m in read(OUT)["messages"]]
    result = {
        "volumes": volumes,
        "numbered_records": sum(volumes.values()),
        "messages": [asdict(m) for m in messages],
        **evaluate(messages),
    }
    if args.write:
        OUT.write_text(json.dumps(result, indent=2) + "\n")
    if result != read(OUT):
        raise ValueError("Check recorded clocks, links and summaries")
    print(f"{len(messages)} messages and {len(PAIRS)} candidate pairs checked")


if __name__ == "__main__":
    main()
