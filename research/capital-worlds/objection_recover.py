"""Check second attachments when the first .xlsx path was unavailable.

This step is confined to the historical sample. No attempts to access protected
spreadsheets. Offline checks replay sealed receipts in both passes.
"""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from objection_archive import (
    ENDPOINT,
    LOCAL,
    MAX_BYTES,
    key,
    kind,
    pack,
    private,
    sha,
    unpack,
)
from objection_inputs import PREFIX

LATER = "second.tar.xz"


def second_doc(doc):
    return f"https://{ENDPOINT}/{key(doc)}/attachment_2.xlsx"


def capture(docs, folder):
    folder = private(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for i, doc in enumerate(docs):
        receipt = folder / (key(doc) + ".json")
        dest = folder / (key(doc) + ".bin")
        if receipt.exists():
            continue
        req = Request(
            second_doc(doc),
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; ResearchLab/1.0; historical research)"
            },
        )
        try:
            with urlopen(req, timeout=50) as f:
                data = f.read(MAX_BYTES + 1)
                if not 0 < len(data) <= MAX_BYTES:
                    raise ValueError("Invalid attachment size")
                dest.write_bytes(data)
                item = [doc, kind(data), len(data), sha(data)]
        except HTTPError as exc:
            if exc.code == 429 or (
                exc.code == 403 and exc.headers.get_content_type() != "application/xml"
            ):
                raise RuntimeError("Stop capture on service block") from exc
            item = [doc, f"http_{exc.code}", 0, None]
        except (URLError, TimeoutError, ConnectionError):
            item = [doc, "network", 0, None]
        receipt.write_text(json.dumps(item) + "\n")
        if i % 50 == 0:
            print(i + 1, "second positions", flush=True)


def recover(book, first, source):
    from objection_forms import cells, decode_objection, decode_request

    needs, offers, availability = first
    docs = sorted(i for i, s in availability.items() if s.startswith("http_") or s == "network")
    needs, offers, availability = needs.copy(), offers.copy(), availability.copy()
    for doc, state, raw in unpack(source, docs):
        if state == "compound" and "EncryptedPackage".encode("utf-16le") in raw:
            state = "protected"
        if state == "zip":
            data = cells(raw)
            if doc in book.requests:
                needs[doc] = decode_request(data)
            else:
                offers[doc] = decode_objection(data)
        availability[doc] = state
    return needs, offers, availability


def main():
    from objection_archive import select
    from objection_inputs import snapshot, supply_records

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    selection = select(supply_records(snapshot(args.root)))
    docs = [
        i
        for i, s, _ in unpack(args.root / PREFIX / "forms.tar.xz", selection)
        if s.startswith("http_") or s == "network"
    ]
    print(len(docs), "missing")
    folder = LOCAL / "docket2"
    if args.live:
        capture(docs, folder)
    if args.pack:
        pack(folder, docs, LOCAL / "inputs" / LATER)


if __name__ == "__main__":
    main()
