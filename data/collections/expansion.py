"""US trade, patent applications, DLA package inventory and OpenAlex literature."""

import json
import shutil
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

import openpyxl
import pyarrow as pa

from data.durable import hashes

from .fetch import packed

TRADE = "https://www.census.gov/foreign-trade/balance/country.xlsx"
PUBLICATION = "https://api.openalex.org/works?filter=title.search:cholangiocarcinoma&per_page=100&select=id,title,doi,ids,referenced_works,cited_by_count,publication_year&sort=cited_by_count:desc"
DVD = "https://publogstorage.blob.core.windows.net/publog/PublogDVD.zip"
MIRROR = "https://huggingface.co/datasets/trentmkelly/uspto-patent-data/resolve/08e7fdf7ec5fe0f21a022f3d83434f0f4a91092c/data/"


def groups(source):
    return {
        "trade-v1": {
            "trade": source(
                TRADE, {"trade": "length(partner_code)=4 AND year>=1985"}, reader="trade"
            )
        },
        "openalex-v1": {
            "works": source(
                PUBLICATION,
                {"works": "work_id IS NOT NULL", "citations": "cited_id IS NOT NULL"},
                reader="works",
                transport="openalex",
            )
        },
        "patents-v1": {
            "patents": source(
                MIRROR,
                {"patents": "application_id IS NOT NULL"},
                reader="patents",
                transport="bundle",
                max_bytes=650_000_000,
            )
        },
        "publog-v1": {
            "publog": source(
                DVD,
                {"publog": "member IS NOT NULL AND bytes>=0"},
                reader="inventory",
                transport="stream",
                max_bytes=2_500_000_000,
            )
        },
    }


def request(url):
    return urlopen(
        Request(url, headers={"User-Agent": "ResearchLab/1.0 (public data archiver)"}), timeout=120
    )


def papers(source):
    pages = {}
    for i in range(20):
        with request(source.url + "&page=" + str(i + 1)) as response:
            raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("Unexpected OpenAlex page size")
        page = json.loads(raw)
        if not page["results"]:
            break
        pages[f"works-{i:02d}.json"] = raw
        if len(page["results"]) < 100:
            break
    return packed(pages), {"pages": len(pages)}


def bundle(path):
    parts = json.loads(Path(__file__).with_name("patent-parts.json").read_bytes())
    with ZipFile(path, "w") as archive:
        for name, expected in parts.items():
            with request(MIRROR + name) as response:
                data = response.read(expected["bytes"] + 1)
            add_part(archive, name, data, expected)


def add_part(archive, name, data, expected):
    from zipfile import ZipInfo

    if len(data) != expected["bytes"] or hashes(data)["sha256"] != expected["sha256"]:
        raise ValueError(f"Patent shard changed: {name}")
    archive.writestr(ZipInfo(name), data)


def trade(db, archive):
    # Excel workbooks are ZIP containers. Do not infer a postal code or a country from a number.
    with open(archive.filename, "rb") as f:
        book = openpyxl.load_workbook(f, read_only=True, data_only=True)
        rows = book["country"].values
        header = next(rows)
        months = (
            "JAN",
            "FEB",
            "MAR",
            "APR",
            "MAY",
            "JUN",
            "JUL",
            "AUG",
            "SEP",
            "OCT",
            "NOV",
            "DEC",
            "YR",
        )
        fields = tuple(side + month for side in "IE" for month in months)
        if header != ("year", "CTY_CODE", "CTYNAME", *fields):
            raise ValueError("Unexpected Census workbook")
        records = [(int(year), code, name, *values) for year, code, name, *values in rows]
        book.close()
    columns = ["year", "partner_code", "partner_name", *header[3:]]
    types = [pa.int32(), pa.string(), pa.string()] + [pa.float64()] * 26
    db.from_arrow(
        pa.Table.from_arrays(
            [
                pa.array(col, type=t)
                for col, t in zip(zip(*records, strict=True), types, strict=True)
            ],
            names=columns,
        )
    ).create("trade")


def works(db, archive):
    rows = []
    edges = []
    for name in archive.namelist():
        for w in json.loads(archive.read(name))["results"]:
            rows.append(
                dict(
                    work_id=w["id"],
                    title=w["title"],
                    doi=w["doi"],
                    pmid=w["ids"].get("pmid"),
                    year=w["publication_year"],
                    cited_by_count=w["cited_by_count"],
                )
            )
            edges.extend((w["id"], target) for target in w["referenced_works"])
    if len(rows) != len({r["work_id"] for r in rows}):
        raise ValueError("Overlapping OpenAlex pages")
    db.from_arrow(pa.Table.from_pylist(rows)).create("works")
    db.from_arrow(
        pa.table({"work_id": [s for s, _ in edges], "cited_id": [t for _, t in edges]})
    ).create("citations")


def patents(db, archive, scratch):
    for i, name in enumerate(archive.namelist()):
        path = Path(scratch) / "shard.parquet"
        with archive.open(name) as src, path.open("wb") as out:
            shutil.copyfileobj(src, out)
        operation = "CREATE TABLE patents AS" if not i else "INSERT INTO patents"
        db.execute(
            operation
            + """
           SELECT applicationNumberText AS application_id, m.inventionTitle AS title,
                  m.filingDate AS filed, m.grantDate AS granted, m.patentNumber AS patent_number,
                  m.firstApplicantName AS applicant, m.cpcClassificationBag AS cpc
           FROM (SELECT applicationNumberText,applicationMetaData m FROM read_parquet(?))
        """,
            [str(path)],
        )
    if db.execute("SELECT count(*) != count(distinct application_id) FROM patents").fetchone()[0]:
        raise ValueError("Duplicate patent applications")


def inventory(db, archive):
    db.from_arrow(
        pa.Table.from_pylist(
            [
                dict(
                    member=item.filename,
                    bytes=item.file_size,
                    compressed=item.compress_size,
                    crc32=item.CRC,
                )
                for item in archive.infolist()
                if not item.is_dir()
            ]
        )
    ).create("publog")
