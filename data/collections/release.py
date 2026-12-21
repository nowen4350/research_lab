"""Immutable input identities, validation and the local ZIP cache."""

import io
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from data.durable import hashes

from .catalog import DEFAULT_GROUP, GROUPS
from .fetch import LIMIT


def identity(lock):
    return hashes(encode(lock))["sha256"]


def encode(lock):
    return (json.dumps(lock, sort_keys=True, indent=2) + "\n").encode()


def group_name(lock):
    if lock["format"] == 1 and "collection" not in lock:
        return DEFAULT_GROUP
    if lock["format"] == 2 and lock.get("collection") in GROUPS:
        return lock["collection"]
    raise ValueError("Unknown collection or release format")


def validate(lock):
    catalog = GROUPS[group_name(lock)]
    if not catalog or lock["sources"].keys() != catalog.keys():
        raise ValueError("Wrong release format or source set")
    for name, row in lock["sources"].items():
        if (
            row["url"] != catalog[name].url
            or type(row["bytes"]) is not int
            or not 0 < row["bytes"] <= LIMIT
            or not re.fullmatch("[a-f0-9]{64}", row["sha256"])
            or not re.fullmatch("[a-f0-9]{32}", row["md5"])
        ):
            raise ValueError(f"Invalid source reference for {name}")


def matches(data, row):
    if hashes(data) != {k: row[k] for k in ("sha256", "md5", "bytes")}:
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
