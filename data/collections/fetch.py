"""Read a small published collection, keeping source files compressed and byte-exact."""

import io
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DELTAS = ("CHANGES/CAGE.zip", "CHANGES/NIIN.zip")
LIMIT = 125_000_000


def packed(files):
    out = io.BytesIO()
    with ZipFile(out, "w") as z:
        for name, data in files.items():
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    return out.getvalue()


def partial(url, size, etag):
    """Let zipfile validate the directory and CRCs using a sparse temporary file."""

    def copy(start, end):
        headers = {"Range": f"bytes={start}-{end}", "If-Match": etag}
        with urlopen(Request(url, headers=headers), timeout=90) as response:
            expected = f"bytes {start}-{end}/{size}"
            if response.status != 206 or response.headers.get("Content-Range") != expected:
                raise ValueError("Unexpected PUB LOG byte range")
            block = response.read(end - start + 2)
            if len(block) != end - start + 1:
                raise ValueError("Incomplete PUB LOG transfer")
            file.seek(start)
            file.write(block)

    with tempfile.TemporaryFile() as file:
        copy(max(0, size - 1048576), size - 1)
        with ZipFile(file) as archive:
            for name in DELTAS:
                info = archive.getinfo(name)
                if max(info.file_size, info.compress_size) > LIMIT:
                    raise ValueError("Unexpected PUB LOG member size")
                start = info.header_offset
                copy(start, min(size - 1, start + info.compress_size + 131072))
            return packed({name: archive.read(name) for name in DELTAS})


def download(source):
    if source.transport == "assembly":
        from . import assembly

        return assembly.download()
    if source.transport == "uslci":
        from . import inventory_lca

        return inventory_lca.download(source)
    if source.transport == "filers":
        from . import supply

        return supply.download()
    if source.transport == "sample":
        from .procurement import sample

        return sample()
    if source.transport == "pmc":
        from . import health

        return health.download(source)
    if source.transport == "openalex":
        from .expansion import papers

        return papers(source)
    url = source.url
    if source.transport == "ranges":
        with urlopen(Request(url, method="HEAD"), timeout=30) as head:
            tag = head.headers["ETag"]
            size = int(head.headers["Content-Length"])
            date = head.headers["Last-Modified"]
        if not tag or not date:
            raise ValueError("Missing DLA version")
        return partial(url, size, tag), {"etag": tag, "modified": date}
    with urlopen(
        Request(url, headers={"User-Agent": "ResearchLab/1.0 (public data archiver)"}), timeout=120
    ) as response:
        data = response.read(LIMIT + 1)
        if not 0 < len(data) <= LIMIT:
            raise ValueError(f"Unexpected transfer size for {url}")
        if source.transport == "plain":
            data = packed({source.member: data})
        return data, {}
