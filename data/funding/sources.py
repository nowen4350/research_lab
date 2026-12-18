"""Identify full Treasury and NIH ZIPs, pin their bytes and fetch only on request."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

TREASURY = "https://files.usaspending.gov/award_data_archive/"
EXPORTER = "https://reporter.nih.gov/exporter/"
TABLES = {"links": ("linktables", "PUBLNK"), "projects": ("projects", "PRJ")}
ASSISTANCE = re.compile(r"FY(\d{4})_(All|\d{3})_Assistance_Full_(\d{8})\.zip")
NIH = re.compile(r"NIH-(links|projects)-(\d{4})\.zip")
MAX_PART = 5_000_000_000


def identify(name):
    if match := ASSISTANCE.fullmatch(name):
        year, agency, date = match.groups()
        datetime.strptime(date, "%Y%m%d")
        return int(year), agency
    if match := NIH.fullmatch(name):
        return int(match[2]), match[1]
    raise ValueError(f"Expected a full assistance archive or NIH table, got {name}")


def relation(scope):
    return scope if scope in TABLES else "actions"


def url(name):
    year, scope = identify(name)
    if scope in TABLES:
        return f"{EXPORTER}{TABLES[scope][0]}/download/{year}"
    return TREASURY + name


@contextmanager
def members(path):
    """Check partition identity even when a ZIP was repackaged on another date."""
    year, scope = identify(path.name)
    with ZipFile(path) as archive:
        names = archive.namelist()
        if scope in TABLES:
            if len(names) != 1 or not re.fullmatch(
                rf"RePORTER_{TABLES[scope][1]}_C_(?:FY)?{year}\.csv", names[0], re.I
            ):
                raise ValueError(f"Unexpected NIH table in {path.name}")
        else:
            pattern = re.compile(rf"FY{year}_{scope}_Assistance_Full_(\d{{8}})_(\d+)\.csv")
            matches = [pattern.fullmatch(item) for item in names]
            if (
                not names
                or not all(matches)
                or len({m[1] for m in matches}) != 1
                or sorted(int(m[2]) for m in matches) != list(range(1, len(names) + 1))
            ):
                raise ValueError(f"Unexpected assistance members in {path.name}")
        yield archive


def hashes(stream):
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    while chunk := stream.read(4 * 1024**2):
        size += len(chunk)
        sha.update(chunk)
        md5.update(chunk)
    return {"bytes": size, "sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def checked(path, expected=None):
    with path.open("rb") as stream:
        actual = hashes(stream)
    if expected is not None and expected != actual:
        raise ValueError(f"Unexpected source bytes for {path.name}")
    with members(path):
        return actual


def validate(lock):
    if lock["format"] != 1 or not lock["sources"]:
        raise ValueError("Empty or unknown funding release")
    coverage = {}
    for name, row in lock["sources"].items():
        year, scope = identify(name)
        if (
            type(row["bytes"]) is not int
            or not 0 < row["bytes"] <= MAX_PART
            or not re.fullmatch("[a-f0-9]{64}", row["sha256"])
            or not re.fullmatch("[a-f0-9]{32}", row["md5"])
        ):
            raise ValueError(f"Invalid file reference for {name}")
        previous = coverage.setdefault((year, relation(scope)), set())
        if scope in previous or "All" in previous or (scope == "All" and previous):
            raise ValueError(f"Overlapping coverage for {name}")
        previous.add(scope)
    return lock


def encode(lock):
    return (json.dumps(validate(lock), sort_keys=True, indent=2) + "\n").encode()


def identity(lock):
    return hashlib.sha256(encode(lock)).hexdigest()


def pin(folder):
    parts = {}
    for path in sorted(folder.glob("*.zip")):
        parts[path.name] = checked(path)
        with members(path) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"Corrupt source ZIP {path.name}")
    return validate({"format": 1, "sources": parts})


def download(target, row):
    subprocess.run(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--connect-timeout",
            "30",
            "--retry",
            "3",
            "--limit-rate",
            "8M",
            "--max-filesize",
            str(row["bytes"]),
            "--output",
            str(target),
            url(target.name),
        ],
        check=True,
    )


def acquire(lock, folder, fetch=None):
    """Use the exact local bytes first. Never replace a changed or incomplete input."""
    parts = validate(lock)["sources"]
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    missing = {}
    for name, row in parts.items():
        path = folder / name
        if path.exists():
            checked(path, row)
        else:
            missing[name] = row
    if missing and not fetch:
        raise ValueError(f"Missing {len(missing)} pinned ZIPs. Supply them or request a download.")
    if sum(row["bytes"] for row in missing.values()) > shutil.disk_usage(folder).free:
        raise ValueError("Insufficient space for the selected ZIPs")
    for name, row in missing.items():
        with TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / name
            fetch(path, row)
            checked(path, row)
            os.link(path, folder / name)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("manifest", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--pin", action="store_true")
    action.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if args.pin:
        lock = pin(args.folder)
        with args.manifest.open("xb") as out:
            out.write(encode(lock))
    else:
        lock = json.loads(args.manifest.read_bytes())
        acquire(lock, args.folder, download if args.download else None)
    parts = lock["sources"]
    print(identity(lock), len(parts), "ZIPs,", sum(x["bytes"] for x in parts.values()), "bytes")


if __name__ == "__main__":
    main()
