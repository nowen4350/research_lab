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
from .readers import revisions_for
from .release import (
    check_file,
    copy_stream,
    encode,
    file_hashes,
    group_name,
    identity,
    install,
    matches,
    paths,
    validate,
)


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


def pin_file(root, source, path):
    if not 0 < path.stat().st_size <= source.max_bytes:
        raise ValueError("Source exceeds limit")
    with ZipFile(path) as archive:
        if not archive.namelist() or archive.testzip():
            raise ValueError("Invalid archive")
    row = {"url": source.url, **file_hashes(path)}
    destination = root / (row["sha256"] + ".zip")
    if destination.exists():
        check_file(destination, row)
    else:
        path.rename(destination)
    return row


def acquire(root, source, prior):
    if source.transport in {"bundle", "stream", "treasury", "trademark", "csv_stream", "atlas"}:
        from .expansion import bundle, request

        with tempfile.TemporaryDirectory(dir=root) as scratch:
            path = Path(scratch) / "download.zip"
            if source.transport == "atlas":
                from . import atlas

                atlas.download(path, source)
            elif source.transport == "csv_stream":
                from urllib.request import urlopen

                with urlopen(source.url, timeout=480) as response:
                    pack_stream(response, path, source)
            elif source.transport == "trademark":
                from . import trademarks

                trademarks.bundle(path, source)
            elif source.transport != "bundle":
                from .procurement import export_url

                url, expected = (
                    export_url() if source.transport == "treasury" else (source.url, None)
                )
                with request(url) as response:
                    copy_stream(response, path, source.max_bytes)
            else:
                bundle(path)
            row = pin_file(root, source, path)
            if source.transport == "treasury":
                row["reported_rows"] = expected
            return row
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
        check_file(path, lock["sources"][name])
    return files


def pin(root, group, sources):
    lock = {"format": 1} if group == DEFAULT_GROUP else {"format": 2, "collection": group}
    lock["sources"] = sources
    files = verified_files(root, lock)

    def candidate(path):
        counts = build(files, path, "candidate", GROUPS[group])
        for key, row in sources.items():
            if "reported_rows" in row and counts[key] != row["reported_rows"]:
                raise ValueError(f"Row count differs from provider for {key}")
        return counts

    if group in {"atlas-v1", "atlas-bilateral-v1"}:
        # Keep the large, already validated build. Its content ID needs the final row counts.
        revised = revisions_for(group, GROUPS[group])
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "build"
            stage.mkdir()
            path = stage / "data.duckdb"
            lock["counts"] = candidate(path)
            release = identity(lock)
            folder, node = location(root, lock, revised)
            if not folder.exists():
                with duckdb.connect(str(path)) as db:
                    db.execute("UPDATE provenance SET release_id=?", [release])
                seal(stage, folder, node)
    else:
        lock["counts"] = candidate(":memory:")
    return lock


def location(root, lock, revised):
    """Readers at their first revision keep the paths and receipts they already have."""
    release = identity(lock)
    node = {"release": release, "recipe": RECIPE, "counts": lock["counts"]}
    folder = f"{release}-v{RECIPE}"
    if revised:
        node["readers"] = revised
        folder += "-" + marts.fingerprint(revised)[:12]
    return root / folder, node


def seal(stage, folder, node):
    record = marts.receipt(stage / "data.duckdb", node)
    (stage / "receipt.json").write_bytes(encode(record))
    stage.rename(folder)


def database(root, lock, files=None):
    catalog = GROUPS[group_name(lock)]
    release = identity(lock)
    folder, node = location(root, lock, revisions_for(group_name(lock), catalog))
    if files is not None and not folder.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "build"
            stage.mkdir()
            candidate = stage / "data.duckdb"
            if build(files, candidate, release, catalog) != lock["counts"]:
                raise ValueError("Counts differ from lock")
            seal(stage, folder, node)
    marts.checked(folder, expected=node)
    path = folder / "data.duckdb"
    with duckdb.connect(str(path), read_only=True) as db:
        if (
            db.execute("FROM provenance").fetchall() != [(release, RECIPE)]
            or check(db, catalog) != lock["counts"]
        ):
            raise ValueError("Invalid cached database")
    return path


def attach(db, root, lock, alias="base"):
    """Check a locked collection and attach its existing database read-only."""
    marts.attach(db, database(root, lock), alias)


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


def pack_stream(response, path, source):
    from zipfile import ZIP_DEFLATED

    with (
        ZipFile(path, "x", compression=ZIP_DEFLATED) as archive,
        archive.open(source.member, "w") as target,
    ):
        total = 0
        while data := response.read(2**20):
            total += len(data)
            if total > source.max_bytes:
                raise ValueError("Input exceeds size limit")
            target.write(data)
