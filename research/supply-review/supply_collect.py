"""Create a new private snapshot from four ZIPs. Only --download uses public data services."""

import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from annual_scan import validate, windows
from ledger_inputs import connect, file_digest
from treasury_inputs import EXPORT, order, refreshed_file

from data.collections.release import copy_stream


def endpoints(year, through, release):
    periods = windows(year, through)
    urls = {}
    if release is not None:
        if not re.fullmatch("[0-9]{8}", release):
            raise ValueError("A Treasury archive date must be YYYYMMDD")
        datetime.strptime(release, "%Y%m%d")
        urls["prime.zip"] = (
            f"https://files.usaspending.gov/award_data_archive/FY{year}_097_Contracts_Full_"
            f"{release}.zip"
        )
    for period in periods:
        name = f"IMDB{period[2:]}.ZIP"
        urls[name] = f"https://www.census.gov/trade/downloads/{period[:4]}/Merch/im_m/{name}"
    return urls


def download(url, path):
    with TemporaryDirectory(dir=path.parent) as temp:
        draft = Path(temp) / path.name
        with urlopen(url, timeout=180) as stream:
            copy_stream(stream, draft, 2_000_000_000)
        with ZipFile(draft) as z:
            if not z.namelist() or z.testzip():
                raise ValueError(f"Damaged ZIP {path.name}")
        path.hardlink_to(draft)


def count_csv(db, path):
    # Independent of the agency and date filters in the normal projection. A
    # physical line count would over-count quoted descriptions with newlines.
    rows = 0
    with ZipFile(path) as z, TemporaryDirectory(dir=path.parent) as temp:
        part = Path(temp) / "part.csv"
        for name in z.namelist():
            if not name.lower().endswith(".csv"):
                continue
            with z.open(name) as stream, part.open("wb") as out:
                shutil.copyfileobj(stream, out, 4 << 20)
            rows += db.execute(
                """SELECT count(*) FROM read_csv(?, header=true, all_varchar=true,
                 delim=',', quote='"', escape='"', max_line_size=8000000)""",
                [str(part)],
            ).fetchall()[0][0]
    if rows <= 0:
        raise ValueError(f"Empty procurement file {path.name}")
    return rows


def collect(folder, year, through, release=None, online=False, history=False):
    urls = endpoints(year, through, release)
    if history and year > 2027:
        raise ValueError("Extend the baseline through the preceding fiscal year first")
    manifest = folder / "snapshot.json"
    if manifest.exists():
        raise FileExistsError("Use scan for an existing snapshot, or choose a new directory")
    if not (folder / "prime.zip").is_file() and not (online and release):
        raise ValueError("Provide prime.zip or --download with --release YYYYMMDD")
    if not online and release:
        raise ValueError("The release date selects a download only")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    files = {}
    for key in sorted({"prime.zip", "sub.zip", *urls}):
        path = folder / key
        source = {"source": "provided locally"}
        if not path.is_file() and online:
            if key == "sub.zip":
                with TemporaryDirectory(dir=folder) as temp:
                    refreshed_file(Path(temp), year)
                    base = Path(temp) / f"fy{year}-{year}"
                    found = json.loads(base.with_suffix(".json").read_text())
                    path.hardlink_to(base.with_suffix(".zip"))
                source = {"url": EXPORT, "request": order(year), "export_rows": found["rows"]}
            else:
                download(urls[key], path)
                source = {"url": urls[key]}
        files[key] = dict(source, sha256=file_digest(path), bytes=path.stat().st_size)
    with connect(folder / "scratch") as db:
        for name in ("prime.zip", "sub.zip"):
            record = files[name]
            record["rows"] = count_csv(db, folder / name)
            if record["rows"] != record.get("export_rows", record["rows"]):
                raise ValueError("The export job and file disagree")
    value = {
        "assembled": datetime.now(UTC).isoformat(),
        "fiscal_year": year,
        "trade_through": through,
        "history": history,
        "files": files,
    }
    validate(value)
    with manifest.open("x") as out:
        json.dump(value, out, indent=2, sort_keys=True)
        out.write("\n")
