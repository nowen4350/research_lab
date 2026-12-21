"""Read a small published collection, keeping source files compressed and byte-exact."""

import io
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

CENSUS = "https://www2.census.gov/"
URLS = {
    "bea": "https://apps.bea.gov/industry/iTables%20Static%20Files/AllTablesSUP.zip",
    "business": CENSUS + "programs-surveys/cbp/datasets/2023/cbp23co.zip",
    "points": CENSUS
    + "geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_zcta_national.zip",
    "areas": CENSUS + "geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt",
    "health": "https://data.cdc.gov/api/v3/views/swc5-untb/export.csv",
    "logistics": "https://publogstorage.blob.core.windows.net/publog/PublogDVD.zip",
}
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


def download(name):
    url = URLS[name]
    if name == "logistics":
        with urlopen(Request(url, method="HEAD"), timeout=30) as head:
            tag = head.headers["ETag"]
            size = int(head.headers["Content-Length"])
            date = head.headers["Last-Modified"]
        if not tag or not date:
            raise ValueError("Missing DLA version")
        return partial(url, size, tag), {"etag": tag, "modified": date}
    with urlopen(url, timeout=120) as response:
        data = response.read(LIMIT + 1)
        if not 0 < len(data) <= LIMIT:
            raise ValueError(f"Unexpected transfer size for {name}")
        if name in ("areas", "health"):
            data = packed({name + ".csv": data})
        return data, {}
