"""Opt-in sequential retrieval of a bounded public docket sample.

Run on the compute checkout only. Files and per-document receipts never leave
the private root. The ordinary replay reads a sealed bundle without networking.
"""

import argparse
import hashlib
import io
import json
import tarfile
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from filing_inputs import HERE, LOCAL, checked, concordance, pages, sha, tariff_lines
from filing_posts import DOCKET, histories, requests

LIMIT = 10 * 1024 * 1024
ENDPOINT = "https://downloads.regulations.gov/{}/attachment_1.pdf"
PILOT_SIZE = 737


def public_id(n, post):
    return f"{DOCKET[n]}-{post.doc:04d}"


def pilot(root, n):
    import openpyxl

    wb = openpyxl.load_workbook(checked(root, f"requests{n}.xlsx"), read_only=True, data_only=True)
    try:
        return wb.active.cell(row=14, column=2).value
    finally:
        wb.close()


def select(n, arrivals, example):
    def order(row):
        tag = "filing-claims-v1/" + public_id(n, row.post)
        return hashlib.sha256(tag.encode("ascii")).digest()

    candidates = [a for a in arrivals if a.initial and public_id(n, a.post) != example]
    chosen = sorted(candidates, key=order)
    return chosen[:PILOT_SIZE] if n == 1 else chosen


def selection(root, n):
    eligible = tariff_lines({i: pages(root, f"action{i}") for i in (1, 2)})[n]
    schedule = concordance(checked(root, "IMDB1804.ZIP"))
    menu = [SimpleNamespace(code=c) for c in schedule if c[:8] in eligible]
    arrivals = histories(requests(root, n, decisions=False), menu, n)
    return [public_id(n, r.post) for r in select(n, arrivals, pilot(root, n))]


def download(doc):
    request = Request(
        ENDPOINT.format(doc),
        headers={"User-Agent": "Mozilla/5.0 (compatible; ResearchLab/1.0; historical research)"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            if int(response.headers.get("Content-Length", 0)) > LIMIT:
                return "oversize", None
            data = response.read(LIMIT + 1)
            if len(data) > LIMIT:
                return "oversize", None
            if not data.lstrip().startswith(b"%PDF"):
                return "not_pdf", None
            return "pdf", data
    except HTTPError as error:
        if error.code == 429:
            raise RuntimeError("Rate limited. Do not continue retrieval.") from error
        if error.code == 403 and error.headers.get_content_type() == "text/html":
            raise RuntimeError("Site unavailable. Stop before gathering more receipts.") from error
        return "http_" + str(error.code), None
    except (URLError, TimeoutError, ConnectionError):
        return "network", None


def private(path):
    dest = Path(path).resolve()
    if (HERE.parents[1] / ".local/filing-signals/v1").resolve() not in dest.parents:
        raise ValueError("Write only inside the private study directory")
    return dest


def retrieve(folder, ids):
    """Re-running reads saved receipts. Successful originals are immutable."""
    folder.mkdir(exist_ok=True, parents=True)
    records = []
    for doc in ids:
        path = folder / (doc + ".pdf")
        receipt = folder / (doc + ".json")
        if receipt.exists():
            info = json.loads(receipt.read_text())
        else:
            status, data = download(doc)
            info = {"id": doc, "status": status}
            if data is not None:
                info.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
                with path.open("xb") as fp:
                    fp.write(data)
            with receipt.open("x") as fp:
                json.dump(info, fp, sort_keys=True)
        if info["id"] != doc or (info["status"] == "pdf" and sha(path) != info["sha256"]):
            raise ValueError("Retrieval receipt mismatch")
        records.append(info)
        if len(records) % 50 == 0:
            print(
                len(records),
                sum(r["status"] == "pdf" for r in records),
                sum(r.get("bytes", 0) for r in records),
                flush=True,
            )
    return records


def pack(folder, records, dest):
    """Preserve original PDFs byte for byte, compress repeated form templates."""
    with tarfile.open(dest, "x:xz", format=tarfile.USTAR_FORMAT, preset=7) as archive:
        payload = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
        manifest = tarfile.TarInfo("receipts.json")
        manifest.size = len(payload)
        archive.addfile(manifest, io.BytesIO(payload))
        for row in records:
            if row["status"] == "pdf":
                name = row["id"] + ".pdf"
                item = tarfile.TarInfo(name)
                item.size = row["bytes"]
                with (folder / name).open("rb") as fp:
                    archive.addfile(item, fp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    parser.add_argument("--download-list", type=int, choices=(1, 2), required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    n = args.download_list
    if n == 2 and not (HERE / "filing-claims-lock.json").is_file():
        raise ValueError("Freeze claim predictions before accessing the held docket")
    folder = private(args.private / f"primary{n}")
    dest = private(args.private / f"forms{n}.tar.xz")
    if dest.exists():
        raise FileExistsError("Preserve existing source archive")
    ids = selection(args.root, n)
    records = retrieve(folder, ids)
    if not any(r["status"] == "pdf" for r in records):
        raise ValueError("No PDF evidence")
    pack(folder, records, dest)
    print(
        json.dumps(
            {
                "path": str(LOCAL / dest.name),
                "bytes": dest.stat().st_size,
                "sha256": sha(dest),
                "documents": len(records),
            }
        )
    )


if __name__ == "__main__":
    main()
