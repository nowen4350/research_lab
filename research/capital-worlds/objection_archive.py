"""Opt-in public form capture. Replay uses the sealed archive, never the live service."""

import argparse
import hashlib
import http.client
import io
import json
import tarfile
from pathlib import Path

LOCAL = Path(".local/objection-supply/v1")
ENDPOINT = "downloads.regulations.gov"
DOCKET = "BIS-2018-0006-"
MAX_BYTES = 10 * 1024 * 1024
SELLERS = ("Nucor Corporation", "United States Steel Corporation", "AK Steel Corporation")
SLAB_CODES = frozenset({"7207120010", "7207120050", "7224900045", "7224900055"})


def private(path):
    folder = Path(path).resolve()
    if (Path(__file__).resolve().parents[2] / LOCAL).resolve() not in folder.parents:
        raise ValueError("Capture paths must be in the private study directory")
    return folder


def select(records):
    """All contested requests in CSI's four codes and their big-three objections.

    Outside these codes add the 100 largest and 30 hash draws per seller.
    The input records are (request number, code, request kg, objection number, seller).
    """
    slabs = set()
    extra = {s: [] for s in SELLERS}
    for doc, code, kg, claim, seller in records:
        if code in SLAB_CODES:
            slabs.add(doc)
            if seller in extra:
                slabs.add(claim)
        elif seller in extra:
            extra[seller].append((kg, claim))
    selected = set(slabs)
    for vals in extra.values():
        selected.update(j for _, j in sorted(vals, key=lambda v: (-v[0], v[1]))[:100])
        order = sorted(j for _, j in vals if j not in selected)
        order.sort(key=lambda j: hashlib.sha256(f"steel-v1/{j}".encode()).digest())
        selected.update(order[:30])
    return sorted(selected)


def key(doc):
    return DOCKET + f"{doc:04d}"


def url_path(doc):
    return "/" + key(doc) + "/attachment_1.xlsx"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kind(data):
    if data.startswith(b"PK\x03\x04"):
        return "zip"
    if data.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
        return "compound"
    return "other"


def retrieve(folder, docs):
    """One sequential connection. Do not access protected workbooks."""
    folder = private(folder)
    folder.mkdir(parents=True, exist_ok=True)
    conn = http.client.HTTPSConnection(ENDPOINT, timeout=45)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ResearchLab/1.0; historical research)"}
    try:
        for j, doc in enumerate(docs):
            receipt = folder / (key(doc) + ".json")
            dest = folder / (key(doc) + ".bin")
            if receipt.exists():
                continue
            for trial in range(2):
                try:
                    conn.request("GET", url_path(doc), headers=headers)
                    response = conn.getresponse()
                    code = response.status
                    data = response.read(MAX_BYTES + 1)
                    if code == 429 or (
                        code == 403 and response.headers.get_content_type() != "application/xml"
                    ):
                        raise RuntimeError("Docket service unavailable. Stop capture.")
                    if code == 200:
                        if not 0 < len(data) <= MAX_BYTES:
                            raise ValueError("Invalid attachment size")
                        dest.write_bytes(data)
                        item = [doc, kind(data), len(data), sha(data)]
                    else:
                        item = [doc, f"http_{code}", 0, None]
                    break
                except (OSError, http.client.HTTPException):
                    conn.close()
                    if trial:
                        item = [doc, "network", 0, None]
            receipt.write_text(json.dumps(item) + "\n")
            if j % 250 == 0:
                print("retrieved", j + 1, flush=True)
    finally:
        conn.close()


def pack(folder, docs, target):
    folder = private(folder)
    receipts = [json.loads((folder / (key(doc) + ".json")).read_text()) for doc in docs]
    if not receipts or [r[0] for r in receipts] != docs:
        raise ValueError("Missing or unexpected receipts")

    def add(name, data):
        info = tarfile.TarInfo(name)
        info.size = len(data)
        stream.addfile(info, io.BytesIO(data))

    with tarfile.open(private(target), "x:xz", preset=3) as stream:
        add("receipts.json", json.dumps(receipts, separators=(",", ":")).encode())
        for doc, status, size, digest in receipts:
            if size:
                raw = (folder / (key(doc) + ".bin")).read_bytes()
                if sha(raw) != digest or len(raw) != size or kind(raw) != status:
                    raise ValueError("Unmatched attachment")
                add(key(doc) + ".bin", raw)


def unpack(archive, docs):
    """Stream and check every receipt in order. No extraction onto disk."""
    with tarfile.open(archive, "r|xz") as stream:
        it = iter(stream)

        def read(name):
            member = next(it, None)
            if not member or member.name != name or not member.isfile() or member.size > MAX_BYTES:
                raise ValueError("Unexpected archive member")
            with stream.extractfile(member) as f:
                return f.read()

        receipts = json.loads(read("receipts.json"))
        if not receipts or [r[0] for r in receipts] != docs:
            raise ValueError("Unmatched document selection")
        for doc, status, size, digest in receipts:
            if not size:
                if digest or not (status.startswith("http_") or status == "network"):
                    raise ValueError("Invalid retrieval failure")
                yield doc, status, None
                continue
            raw = read(key(doc) + ".bin")
            if not 0 < size == len(raw) or kind(raw) != status or sha(raw) != digest:
                raise ValueError("Attachment digest mismatch")
            yield doc, status, raw
        if next(it, None) is not None:
            raise ValueError("Unlisted archive member")


def main():
    from objection_inputs import snapshot, supply_records

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    book = snapshot(args.root)
    docs = select(supply_records(book))
    print(len(docs), "attempts", flush=True)
    if args.live:
        retrieve(LOCAL / "docket", docs)
    if args.pack:
        pack(LOCAL / "docket", docs, LOCAL / "inputs/forms.tar.xz")


if __name__ == "__main__":
    main()
