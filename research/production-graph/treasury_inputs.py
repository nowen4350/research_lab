"""Pinned, private annual procurement files. Live refresh is a separate operation."""

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

from data.collections.cache import verified_files
from data.collections.procurement import EXPORT, ORDER

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "collections"
LIMIT = 400_000_000


def results(db, sql, args=()):
    relation = db.execute(sql, args)
    columns = [c[0] for c in relation.description]
    return [dict(zip(columns, row, strict=True)) for row in relation.fetchall()]


def single(db, sql, args=()):
    (row,) = results(db, sql, args)
    return row


def source_lock(name):
    return json.loads((DATA / f"{name}-v1.json").read_bytes())


def order(year):
    window = {"start_date": f"{year - 1}-10-01", "end_date": f"{year}-09-30"}
    return {**ORDER, "filters": {**ORDER["filters"], "date_range": window}}


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified_years(root, manifest):
    if manifest["endpoint"] != EXPORT or not manifest["years"]:
        raise ValueError("Unexpected source")
    for key, info in sorted(manifest["years"].items()):
        year = int(key)
        if info["request_sha256"] != request_hash(year) or info["rows"] <= 0:
            raise ValueError(f"Unexpected request or row count in FY{year}")
        if year == 2025:
            lock = source_lock("subawards")
            path = verified_files(root / "source-cache", lock)["subawards"]
            if lock["counts"]["subawards"] != info["rows"]:
                raise ValueError("FY2025 collection changed")
        else:
            path = root / "industry" / f"fy{year}-{year}.zip"
        if path.stat().st_size != info["bytes"] or file_digest(path) != info["sha256"]:
            raise ValueError(f"Unexpected FY{year} file")
        yield year, path, info["rows"]


def request_hash(year):
    return hashlib.sha256(json.dumps(order(year), sort_keys=True).encode()).hexdigest()


def refreshed_file(folder, year):
    """Never overwrite a previous receipt or file. Do not update a published manifest."""
    base = folder / f"fy{year}-{year}"
    archive = base.with_suffix(".zip")
    receipt = base.with_suffix(".json")
    if archive.exists() or receipt.exists():
        raise FileExistsError(base)
    req = Request(
        EXPORT, data=json.dumps(order(year)).encode(), headers={"Content-Type": "application/json"}
    )
    with urlopen(req, timeout=100) as r:
        status = json.load(r)["status_url"]
    if not status.startswith("https://api.usaspending.gov/api/v2/download/status?"):
        raise ValueError("Unexpected job endpoint")
    for _ in range(90):
        with urlopen(status, timeout=90) as r:
            state = json.load(r)
        if state["status"] == "failed":
            raise ValueError("Treasury export failed")
        if state["status"] == "finished":
            break
        time.sleep(25)
    else:
        raise TimeoutError(f"Treasury job for {year}")
    url = state["file_url"]
    if not url.startswith("https://files.usaspending.gov/generated_downloads/"):
        raise ValueError("Unexpected download host")
    with TemporaryDirectory(dir=folder) as folder_name:
        tmp = Path(folder_name) / "annual.zip"
        with urlopen(url, timeout=120) as response, tmp.open("xb") as out:
            while chunk := response.read(2**20):
                if out.tell() + len(chunk) > LIMIT:
                    raise ValueError("Oversized download")
                out.write(chunk)
        with ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise ValueError("CRC failure")
        archive.hardlink_to(tmp)
    meta = {
        "request": order(year),
        "rows": int(state["total_rows"]),
        "bytes": archive.stat().st_size,
        "sha256": file_digest(archive),
    }
    with receipt.open("x") as stream:
        stream.write(json.dumps(meta, indent=2) + "\n")


def ingest(db, archive, table, projection, total, where, *, append=False, scratch=None):
    """Load only study columns. The expanded CSV lives one member at a time on tmpfs."""
    with ZipFile(archive) as z, TemporaryDirectory(dir=scratch) as tmp:
        path = Path(tmp) / "part.csv"
        start = db.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0] if append else 0
        members = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if not members:
            raise ValueError("No CSV members")
        for i, name in enumerate(members):
            with z.open(name) as stream, path.open("wb") as out:
                shutil.copyfileobj(stream, out, 4 << 20)
            action = (
                f"INSERT INTO {table} BY NAME" if i or append else f"CREATE TEMP TABLE {table} AS"
            )
            db.execute(
                f"""
                {action} SELECT {projection}
                FROM read_csv(?, header=true, all_varchar=true, delim=',',
                    quote='"', escape='"', max_line_size=8000000)
                WHERE {where}
            """,
                [str(path)],
            )
            path.unlink()
        count = db.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]
        if count - start != total or not total:
            raise ValueError(f"{table} has {count - start} eligible rows instead of {total}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Request a separate live Treasury vintage")
    ap.add_argument("destination", type=Path)
    ap.add_argument("years", type=int, nargs="+")
    args = ap.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for y in args.years:
        refreshed_file(args.destination, y)
