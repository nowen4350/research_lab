"""Optional extension of the form audit. Does not alter the initial receipts."""

import argparse
from pathlib import Path

from objection_archive import LOCAL, SLAB_CODES, pack, retrieve, select, unpack
from objection_inputs import PREFIX, snapshot, supply_records
from objection_recover import capture

FIRST = "paired.tar.xz"
NEXT = "paired2.tar.xz"


def panel(book):
    earlier = set(select(supply_records(book)))
    rows = [
        (r, c)
        for r, c in book.pairs()
        if r.china or (r.code not in SLAB_CODES and c.doc in earlier)
    ]
    docs = sorted(({r.doc for r, c in rows} | {c.doc for r, c in rows}) - earlier)
    if len(rows) != 1643 or len(docs) != 2578 or sum(r.china for r, c in rows) != 1261:
        raise ValueError("Changed pairing panel")
    return rows, docs


def missing(source, docs):
    return [i for i, s, raw in unpack(source, docs) if s.startswith("http_") or s == "network"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    rows, docs = panel(snapshot(args.root))
    print("Additional historical links and documents", len(rows), len(docs), flush=True)
    if args.live:
        for name in (FIRST, NEXT):
            folder = LOCAL / ("capture-" + name)
            target = LOCAL / "inputs" / name
            if not target.exists():
                if name == FIRST:
                    retrieve(folder, docs)
                else:
                    capture(docs, folder)
                pack(folder, docs, target)
            docs = missing(target, docs)
            print("Missing after", name, len(docs), flush=True)
    else:
        for name in (FIRST, NEXT):
            docs = missing(args.root / PREFIX / name, docs)
            print("Missing after", name, len(docs), flush=True)


if __name__ == "__main__":
    main()
