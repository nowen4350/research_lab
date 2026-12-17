"""Discover NLM's file sequence and checkpoint each compressed file after verification."""

import hashlib
import http.client
import json
import os
import re
import shutil
import time
from dataclasses import asdict, dataclass
from pathlib import Path

HOST = "ftp.ncbi.nlm.nih.gov"
NAME = re.compile(r"pubmed(\d{2})n(\d{4,})\.xml\.gz")
MIB = 1024 * 1024


@dataclass(frozen=True)
class Source:
    section: str
    name: str

    def __post_init__(self):
        if self.section not in ("baseline", "updatefiles") or not NAME.fullmatch(self.name):
            raise ValueError(f"Invalid NLM source {self}")

    @property
    def epoch(self):
        return self.name[6:8]

    @property
    def number(self):
        return int(self.name[9:-7])

    @property
    def path(self):
        return f"{self.section}/{self.name}"


def sequence(baseline: str, updates: str) -> list[Source]:
    files = []
    for section, html in (("baseline", baseline), ("updatefiles", updates)):
        links = re.findall(r'href="([^"]+)"', html)
        names = [n for n in links if NAME.fullmatch(n)]
        checks = {n.removesuffix(".md5") for n in links if n.endswith(".xml.gz.md5")}
        if set(names) != checks or not names:
            raise ValueError(f"Missing files or checksums in {section}. Retry after NLM finishes.")
        files.extend(sorted((Source(section, n) for n in names), key=lambda f: f.number))
    if len({f.epoch for f in files}) != 1:
        raise ValueError("Mixed baseline years. Check the annual rollover.")
    for i, file in enumerate(files, 1):
        if i != file.number:
            raise ValueError(f"Expected file {i}, found {file.name}")
    return files


def atomic(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()


def checksum(file: Source, content: bytes):
    match = re.fullmatch(
        rb"MD5\(" + re.escape(file.name.encode()) + rb"\)=\s*([a-fA-F0-9]{32})", content.strip()
    )
    if not match:
        raise ValueError(f"Invalid checksum for {file.name}")
    return match[1].decode().lower()


def hash_file(path: Path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


class NLM:
    """One connection, bounded retries. No API, shell or credentials required."""

    def __init__(self):
        self.conn = http.client.HTTPSConnection(HOST, timeout=90)
        self.last = 0

    def get(self, resource: str, dest: Path | None = None, md5=None):
        for attempt in range(6):
            try:
                if delay := max(0, self.last + 0.4 - time.monotonic()):
                    time.sleep(delay)
                self.last = time.monotonic()
                self.conn.request(
                    "GET",
                    "/pubmed/" + resource,
                    headers={"User-Agent": "LiteratureWarehouse/0.1 (private NLM bulk mirror)"},
                )
                with self.conn.getresponse() as response:
                    if response.status != 200:
                        raise OSError(f"HTTP {response.status} for {resource}")
                    if dest is None:
                        data = response.read(8 * MIB)
                        if len(data) == 8 * MIB:
                            raise ValueError(f"Oversize NLM index or checksum: {resource}")
                        return data
                    part = dest.with_suffix(".gz.part")
                    digest = hashlib.md5()
                    with part.open("wb") as out:
                        while block := response.read(MIB):
                            out.write(block)
                            digest.update(block)
                    if digest.hexdigest() != md5:
                        raise OSError(f"MD5 mismatch for {resource}")
                    part.replace(dest)
                    return None
            except (OSError, http.client.HTTPException) as e:
                self.conn.close()
                if attempt == 5:
                    raise
                print(f"retry {resource} after {e}", flush=True)
                time.sleep(2 ** (attempt + 1))
        raise AssertionError("unreachable")

    def discover(self):
        return sequence(self.get("baseline/").decode(), self.get("updatefiles/").decode())

    def fetch(self, root: Path, file: Source):
        path = root / "raw" / file.path
        path.parent.mkdir(parents=True, exist_ok=True)
        sidecar = Path(str(path) + ".md5")
        if not sidecar.exists():
            data = self.get(file.path + ".md5")
            checksum(file, data)
            atomic(sidecar, data)
        md5 = checksum(file, sidecar.read_bytes())
        cached = path.exists() and hash_file(path, "md5") == md5
        if not cached:
            if shutil.disk_usage(root).free < 5 * 1024**3:
                raise OSError("Less than 5 GiB free on the data volume")
            self.get(file.path, path, md5)
        return dict(**asdict(file), md5=md5, size=path.stat().st_size), cached


def plan(files, sample=False, previous=None):
    """Check the pinned history before deciding which NLM inputs to retrieve."""
    rows = list(previous["sources"]) if previous else []
    pinned = [Source(r["section"], r["name"]) for r in rows]
    if sample and pinned:
        if not set(pinned).issubset(files):
            raise ValueError("NLM no longer lists this sample. Use a fresh root.")
        files = pinned
    elif sample:
        first = next(i for i, f in enumerate(files) if f.section == "updatefiles")
        files = sorted(
            {files[0], files[first - 2], files[first - 1], files[first], files[-1]},
            key=lambda f: f.number,
        )
    label = "sample" if sample else "full"
    print(f"{label} {len(files)} files ending {files[-1].name}", flush=True)
    if pinned != files[: len(pinned)]:
        raise ValueError("NLM file history changed. Use a new root for a new annual baseline.")
    if rows:
        print(f"Reusing {len(rows)} prior files, {len(files) - len(rows)} new", flush=True)
    return files[len(rows) :]


def fetch(root: Path, sample=False, previous=None):
    client = NLM()
    files = plan(client.discover(), sample, previous)
    rows = list(previous["sources"]) if previous else []
    total = len(rows) + len(files)
    hits = 0
    started = time.monotonic()
    for i, file in enumerate(files, len(rows) + 1):
        row, hit = client.fetch(root, file)
        rows.append(row)
        hits += hit
        if i % 20 == 0 or not hit or i == total:
            print(
                f"{i}/{total} {file.name} {row['size']} bytes {hits} cached "
                f"{time.monotonic() - started:.1f}s",
                flush=True,
            )
    path = root / ("sample-sources.json" if sample else "full-sources.json")
    atomic(path, encode(rows))
    return path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    fetch(args.root, args.sample)
