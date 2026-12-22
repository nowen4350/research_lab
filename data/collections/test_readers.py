import io
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from data.collections import cache, catalog, fetch, readers, release


def test_every_published_group_has_current_pins():
    found = {}
    for group, sources in catalog.GROUPS.items():
        found |= readers.current(group, sources)
        readers.revisions_for(group, sources)
    assert found == {name: pin["sha256"] for name, pin in readers.PINS.items()}


def blocked():
    groups = set()
    for group, sources in catalog.GROUPS.items():
        try:
            readers.revisions_for(group, sources)
        except ValueError as error:
            assert "readers.json" in str(error)
            groups.add(group)
    return groups


def test_changed_code_stops_only_the_groups_that_use_it(tmp_path, monkeypatch):
    edited = tmp_path / "atlas.py"
    edited.write_bytes(Path(readers.atlas.__file__).read_bytes() + b"# edited\n")
    monkeypatch.setitem(readers.MODULES, "atlas", (SimpleNamespace(__file__=str(edited)),))
    assert blocked() == {
        "atlas-v1",
        "atlas-bilateral-v1",
        "atlas-services-v1",
        "atlas-conversions-v1",
    }


def test_changed_columns_stop_only_their_own_group(monkeypatch):
    source = catalog.US["points"]
    changed = {**catalog.US, "points": replace(source, projection=source.projection + ", 1 AS x")}
    monkeypatch.setitem(catalog.GROUPS, "us-v1", changed)
    assert blocked() == {"us-v1"}


def test_revision_builds_beside_the_original_cache(tmp_path, monkeypatch):
    source = catalog.Source(
        "https://example.org/a.csv", {"example": "code IS NOT NULL"}, "a.csv", transport="plain"
    )
    monkeypatch.setitem(catalog.GROUPS, "demo-v1", {"example": source})
    monkeypatch.setattr(fetch, "urlopen", lambda *_, **__: io.BytesIO(b"code\n001\n"))
    lock = cache.refresh(tmp_path, None, None, "demo-v1")
    files = cache.verified_files(tmp_path, lock)
    original = cache.database(tmp_path, lock, files)
    assert original.parent.name == f"{release.identity(lock)}-v2"
    receipt = (original.parent / "receipt.json").read_bytes()
    assert b"readers" not in receipt

    first = readers.PINS["csv"]
    monkeypatch.setitem(readers.PINS, "csv", {**first, "sha256": "0" * 64})
    with pytest.raises(ValueError, match="Reader csv changed"):
        cache.database(tmp_path, lock, files)

    monkeypatch.setitem(readers.PINS, "csv", {**first, "revision": 2})
    with pytest.raises(FileNotFoundError):
        cache.database(tmp_path, lock)
    revised = cache.database(tmp_path, lock, files)
    assert revised.parent != original.parent
    assert b'"csv": 2' in (revised.parent / "receipt.json").read_bytes()

    monkeypatch.setitem(readers.PINS, "csv", first)
    assert cache.database(tmp_path, lock) == original
    assert (original.parent / "receipt.json").read_bytes() == receipt
