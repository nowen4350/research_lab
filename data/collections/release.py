"""Immutable input identities, validation and the local ZIP cache."""

import io
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from data.funding.sources import hashes

from .fetch import LIMIT, URLS


def identity(lock):
    return hashes(io.BytesIO(encode(lock)))["sha256"]


def encode(lock):
    return (json.dumps(lock, sort_keys=True, indent=2) + "\n").encode()


def validate(lock):
    if lock["format"] != 1 or lock["sources"].keys() != URLS.keys():
        raise ValueError("Wrong release format or source set")
    for name, row in lock["sources"].items():
        if (
            row["url"] != URLS[name]
            or not 0 < row["bytes"] <= LIMIT
            or not re.fullmatch("[a-f0-9]{64}", row["sha256"])
            or not re.fullmatch("[a-f0-9]{32}", row["md5"])
        ):
            raise ValueError(f"Invalid source reference for {name}")


def matches(data, row):
    if hashes(io.BytesIO(data)) != {k: row[k] for k in ("sha256", "md5", "bytes")}:
        raise ValueError("Unexpected archive content")


def install(path, data, row):
    matches(data, row)
    with ZipFile(io.BytesIO(data)) as archive:
        if not archive.namelist() or archive.testzip():
            raise ValueError("Invalid archive")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / path.name
        candidate.write_bytes(data)
        os.replace(candidate, path)


def paths(root, lock):
    validate(lock)
    return {name: root / (row["sha256"] + ".zip") for name, row in lock["sources"].items()}
