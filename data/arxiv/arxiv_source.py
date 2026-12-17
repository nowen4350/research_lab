"""Fetch the pinned Cornell metadata release. Public HTTPS, resumable, no account."""

import argparse
import hashlib
import http.client
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

MIB = 1024 * 1024
MEMBER = "arxiv-metadata-oai-snapshot.json"


@dataclass(frozen=True)
class Release:
    version: int
    size: int
    md5: str
    expanded: int

    @property
    def url(self):
        return (
            "https://www.kaggle.com/api/v1/datasets/download/Cornell-University/arxiv"
            f"?datasetVersionNumber={self.version}"
        )


# Version, length and provider's content MD5 from the public archive response.
PIN = Release(316, 1_921_797_527, "12d86590298877519483969c80744d38", 5_799_438_572)


def digest(path, method="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, method).hexdigest()


def verify(path, release=PIN):
    if path.stat().st_size != release.size or digest(path, "md5") != release.md5:
        raise ValueError(f"Archive length or content digest differs from release {release.version}")
    with ZipFile(path) as z:
        if z.namelist() != [MEMBER] or z.getinfo(MEMBER).file_size != release.expanded:
            raise ValueError("Expected exactly the pinned metadata file")


def transfer(path, release, open_url):
    offset = path.stat().st_size if path.exists() else 0
    if offset >= release.size:
        return
    headers = {"User-Agent": "ResearchLab/1.0", "Range": f"bytes={offset}-"}
    with open_url(Request(release.url, headers=headers), timeout=90) as response:
        if response.status == 206:
            expected = f"bytes {offset}-{release.size - 1}/{release.size}"
            if response.getheader("Content-Range") != expected:
                raise ValueError("Unexpected range for the pinned archive")
        elif offset or response.status != 200:
            raise ValueError("Server did not honor the resume offset")
        if int(response.getheader("Content-Length")) != release.size - offset:
            raise ValueError("Unexpected archive size")
        with path.open("ab") as out:
            while data := response.read(2 * MIB):
                out.write(data)
        if path.stat().st_size < release.size:
            raise ConnectionError("Incomplete download")


def fetch(folder, release=PIN, open_url=urlopen):
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"arxiv-{release.version}.zip"
    if target.exists():
        verify(target, release)
        return target
    partial = target.with_suffix(".zip.part")
    for attempt in range(5):
        try:
            transfer(partial, release, open_url)
            break
        except (OSError, http.client.HTTPException) as exc:
            if attempt == 4 or isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429:
                raise
            time.sleep(2**attempt)
    verify(partial, release)
    partial.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    path = fetch(parser.parse_args().folder)
    print(path, digest(path))
