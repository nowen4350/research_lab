"""Fetch just the Parquet row group containing one arXiv paper."""

import argparse
import io
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

import pyarrow.parquet as pq
from botocore.exceptions import BotoCoreError, ClientError
from text_archive import DEFAULT, HERE, INDEX, PREFIX, checked_locator, hashes
from text_mirror import plan


class ObjectReader(io.RawIOBase):
    """Seek within one immutable object. Every GET is bounded and version-checked."""

    def __init__(self, store, name, size, md5):
        self.store = store
        self.key = PREFIX + "papers/" + name
        self.md5 = md5
        self.size = size
        self.offset = self.bytes_read = self.requests = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.offset

    def seek(self, offset, whence=io.SEEK_SET):
        start = {io.SEEK_SET: 0, io.SEEK_CUR: self.offset, io.SEEK_END: self.size}[whence]
        if start + offset < 0:
            raise ValueError("Negative file position")
        self.offset = start + offset
        return self.offset

    def read(self, size=-1):
        end = self.size if size is None or size < 0 else min(self.offset + size, self.size)
        if end <= self.offset:
            return b""
        bounds = f"{self.offset}-{end - 1}"
        response = self.store.client.get_object(
            Bucket=self.store.bucket, Key=self.key, Range=f"bytes={bounds}", IfMatch=f'"{self.md5}"'
        )
        self.requests += 1
        with response["Body"] as f:
            if (
                response.get("ContentRange") != f"bytes {bounds}/{self.size}"
                or response["ETag"].strip('"') != self.md5
            ):
                raise ValueError("Unexpected R2 byte range or content")
            data = f.read(end - self.offset + 1)
        if len(data) != end - self.offset:
            raise ValueError("Incomplete R2 byte range")
        self.bytes_read += len(data)
        self.offset = end
        return data


def locate(folder, paper_id):
    manifest = checked_locator(folder)
    result = pq.read_table(folder / INDEX, filters=[("arxiv_id", "=", paper_id)], use_threads=False)
    if result.num_rows != 1:
        raise ValueError("Paper ID missing or ambiguous in this Markdown release")
    row = result.to_pylist()[0]
    return row, manifest["parts"][row["part"]]


def extract(source, row):
    with pq.ParquetFile(source, pre_buffer=False, page_checksum_verification=True) as f:
        group = f.read_row_group(row["row_group"], columns=["arxiv_id", "text"], use_threads=False)
        i = row["row_index"]
        if group["arxiv_id"][i].as_py() != row["arxiv_id"]:
            raise ValueError("ID does not match the requested paper")
        text = group["text"][i].as_py()
        if not text or len(text.encode()) != row["text_bytes"]:
            raise ValueError("Missing or incomplete Markdown")
        return text


def read_local(folder, row, info):
    """Use only an already downloaded file, with no implicit cloud fallback."""
    part = row["part"]
    path = plan(folder, {part: info})[part]
    if not path.is_file():
        raise ValueError(f"Missing compressed file {part}")
    return extract(path, row), {"requests": 0, "bytes_fetched": 0}


def read_text(store, row, info):
    with ObjectReader(store, row["part"], info["bytes"], info["md5"]) as source:
        # For tiny parts the footer request would overlap much of the data.
        stream = source
        if info["bytes"] <= 1024**2:
            data = source.read()
            if hashes(data)["sha256"] != info["sha256"]:
                raise ValueError("Checksum mismatch for the Markdown part")
            stream = io.BytesIO(data)
        text = extract(stream, row)
        return text, {"requests": source.requests, "bytes_fetched": source.bytes_read}


def cached_text(folder, row, read):
    """Keep only requested papers. A warm lookup works without cloud access."""
    target = folder / "cache" / ("arxiv-" + quote(row["arxiv_id"], safe=""))
    paper = target / "paper.md"
    if target.exists():
        info = json.loads((target / "checks.json").read_bytes())
        if (
            info["row"] != row
            or paper.stat().st_size != row["text_bytes"]
            or hashes(paper.read_bytes()) != info["content"]
        ):
            raise ValueError("Cached paper differs from its recorded ID, length or checksum")
        return paper, {"requests": 0, "bytes_fetched": 0}
    content, details = read()
    data = content.encode()
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=target.parent) as scratch:
        bundle = Path(scratch) / "paper"
        bundle.mkdir(mode=0o700)
        (bundle / "paper.md").write_bytes(data)
        (bundle / "checks.json").write_text(json.dumps({"row": row, "content": hashes(data)}))
        bundle.rename(target)
    return paper, details


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEFAULT)
    parser.add_argument("--offline", action="store_true", help="never fetch a missing part from R2")
    parser.add_argument("id", help="arXiv identifier without version suffix")
    output = parser.add_mutually_exclusive_group()
    output.add_argument(
        "--cache", action="store_true", help="fetch once and reuse private Markdown"
    )
    output.add_argument(
        "--out", type=Path, help="save to a new private file, otherwise locate only"
    )
    args = parser.parse_args()
    try:
        row, info = locate(args.folder, args.id.strip().removeprefix("arxiv:"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    def fetch():
        if args.offline or (args.folder / "papers" / row["part"]).exists():
            return read_local(args.folder, row, info)
        sys.path.insert(0, str(HERE.parent / "pubmed"))
        from warehouse.storage import R2, safe_error

        try:
            return read_text(R2(), row, info)
        except (BotoCoreError, ClientError) as exc:
            parser.error(safe_error(exc))

    if args.out or args.cache:
        if not row["text_bytes"]:
            parser.error("No extracted Markdown for this paper")
        try:
            if args.cache:
                path, details = cached_text(args.folder, row, fetch)
            else:
                path = args.out
                if path.exists():
                    parser.error("The requested output file already exists")
                content, details = fetch()
                path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with path.open("xb") as target:
                    target.write(content.encode())
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        row.update(details, file=str(path.resolve()))
    print(json.dumps(row, indent=2))


if __name__ == "__main__":
    main()
