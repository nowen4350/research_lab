"""Acquire sources and build local databases from verified archives."""

import io
import tempfile
from pathlib import Path
from zipfile import ZipFile

import duckdb

from data import marts
from data.durable import hashes

from .build import build, check
from .catalog import DEFAULT_GROUP, GROUPS, RECIPE
from .fetch import download
from .release import encode, group_name, identity, install, matches, paths, validate


def reusable(path, source, prior, row, data):
    try:
        matches(path.read_bytes(), prior)
    except ValueError:
        return False
    if prior == row:
        return True
    # Provider ZIPs are already canonical. Only compare members of wrappers we made.
    if source.transport == "zip":
        return False
    with ZipFile(path) as old, ZipFile(io.BytesIO(data)) as new:
        return old.namelist() == new.namelist() and all(
            old.read(name) == new.read(name) for name in new.namelist()
        )


def acquire(root, source, prior):
    data, meta = download(source)
    row = {"url": source.url, **meta, **hashes(data)}
    if prior:
        path = root / (prior["sha256"] + ".zip")
        if path.exists() and reusable(path, source, prior, row, data):
            return prior
    install(root / (row["sha256"] + ".zip"), data, row)
    return row


def refresh(root, previous, selected, group=None):
    if previous:
        validate(previous)
        if group and group != group_name(previous):
            raise ValueError("Refresh must use the same collection")
        group = group_name(previous)
    group = group or DEFAULT_GROUP
    catalog = GROUPS[group]
    if selected and (not previous or not set(selected) <= catalog.keys()):
        raise ValueError("Selective refresh needs an existing lock and matching sources")
    sources = dict(previous["sources"]) if previous else {}
    for name in selected or catalog:
        sources[name] = acquire(root, catalog[name], sources.get(name))
        print(name, sources[name]["bytes"], flush=True)
    return pin(root, group, sources)


def subset(root, previous, group):
    validate(previous)
    if not GROUPS[group].keys() <= previous["sources"].keys():
        raise ValueError("Missing sources for subset")
    return pin(root, group, {k: previous["sources"][k] for k in GROUPS[group]})


def verified_files(root, lock):
    files = paths(root, lock)
    for name, path in files.items():
        matches(path.read_bytes(), lock["sources"][name])
    return files


def pin(root, group, sources):
    lock = {"format": 1} if group == DEFAULT_GROUP else {"format": 2, "collection": group}
    lock["sources"] = sources
    lock["counts"] = build(verified_files(root, lock), ":memory:", "candidate", GROUPS[group])
    return lock


def database(root, lock, files):
    catalog = GROUPS[group_name(lock)]
    release = identity(lock)
    node = {"release": release, "recipe": RECIPE, "counts": lock["counts"]}
    folder = root / f"{release}-v{RECIPE}"
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "build"
            stage.mkdir()
            candidate = stage / "data.duckdb"
            if build(files, candidate, release, catalog) != lock["counts"]:
                raise ValueError("Counts differ from lock")
            (stage / "receipt.json").write_bytes(encode(marts.receipt(candidate, node)))
            stage.rename(folder)
    marts.checked(folder, expected=node)
    path = folder / "data.duckdb"
    with duckdb.connect(str(path), read_only=True) as db:
        if (
            db.execute("FROM provenance").fetchall() != [(release, RECIPE)]
            or check(db, catalog) != lock["counts"]
        ):
            raise ValueError("Invalid cached database")
    return path


def local(root, lock, action):
    files = verified_files(root, lock)
    if action == "build":
        print(database(root, lock, files))
    print(
        len(files),
        "archives",
        sum(p.stat().st_size for p in files.values()),
        "bytes",
        identity(lock),
    )
