"""Acquire sources and build local databases from verified archives."""

import io
import os
import tempfile
from pathlib import Path

import duckdb

from data.funding.sources import hashes

from .build import build, check
from .fetch import URLS, download
from .release import identity, install, matches, paths


def refresh(root, previous, selected):
    sources = dict(previous["sources"]) if previous else {}
    for name in selected or URLS:
        data, meta = download(name)
        row = {"url": URLS[name], **meta, **hashes(io.BytesIO(data))}
        install(root / (row["sha256"] + ".zip"), data, row)
        sources[name] = row
        print(name, row["bytes"], flush=True)
    files = paths(root, {"format": 1, "sources": sources})
    for name, path in files.items():
        matches(path.read_bytes(), sources[name])
    return {"format": 1, "sources": sources, "counts": build(files, ":memory:", "candidate")}


def local(root, lock, action):
    files = paths(root, lock)
    for name, path in files.items():
        matches(path.read_bytes(), lock["sources"][name])
    release = identity(lock)
    dbpath = root / (release + "-v1.duckdb")
    if action == "build" and not dbpath.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            candidate = Path(tmp) / dbpath.name
            if build(files, candidate, release) != lock["counts"]:
                raise ValueError("Counts differ from lock")
            os.replace(candidate, dbpath)
    if action == "build":
        with duckdb.connect(str(dbpath), read_only=True) as db:
            if (
                db.execute("FROM provenance").fetchall() != [(release, 1)]
                or check(db) != lock["counts"]
            ):
                raise ValueError("Invalid cached database")
        print(dbpath)
    print(len(files), "archives", sum(p.stat().st_size for p in files.values()), "bytes", release)
