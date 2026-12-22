import shutil
import subprocess
from pathlib import Path

import atlas_data
import duckdb
import pytest


@pytest.fixture
def opened(tmp_path, monkeypatch):
    path = tmp_path / "it's.duckdb"
    with duckdb.connect(str(path)) as db:
        db.execute("CREATE TABLE sample AS SELECT 1 AS x")
    roots = []
    monkeypatch.setattr(atlas_data.cache, "database", lambda root, lock: roots.append(root) or path)
    return roots


@pytest.mark.parametrize("group", atlas_data.INPUTS)
def test_every_study_input_opens_read_only(opened, group):
    with duckdb.connect() as db:
        atlas_data.attach(db, group)
        assert db.execute("FROM base.sample").fetchall() == [(1,)]
        with pytest.raises(duckdb.Error, match="read-only"):
            db.execute("INSERT INTO base.sample VALUES (2)")


@pytest.mark.parametrize(
    ("setting", "expected"),
    [
        (None, atlas_data.ROOT / ".local/collections"),
        ("shared/atlas", atlas_data.ROOT / "shared/atlas"),
        ("/data/collections", Path("/data/collections")),
    ],
)
def test_collections_root(opened, monkeypatch, setting, expected):
    monkeypatch.delenv("ATLAS_COLLECTIONS", raising=False)
    if setting:
        monkeypatch.setenv("ATLAS_COLLECTIONS", setting)
    with duckdb.connect() as db:
        atlas_data.attach(db, "atlas-v1")
    assert opened == [expected]


def test_changed_release_is_never_opened(opened, monkeypatch):
    monkeypatch.setitem(atlas_data.INPUTS, "atlas-v1", "0" * 64)
    with duckdb.connect() as db, pytest.raises(ValueError, match="Changed atlas-v1"):
        atlas_data.attach(db, "atlas-v1")
    assert not opened


@pytest.mark.skipif(not shutil.which("just"), reason="just is not installed")
@pytest.mark.parametrize(
    ("args", "expected"),
    [([], ".local/collections"), (["/data/two words"], "/data/two words")],
)
def test_recipe_accepts_the_directory_supplied_by_a_replay(args, expected):
    command = ["just", "--justfile", str(atlas_data.ROOT / "justfile"), "--dry-run"]
    done = subprocess.run(
        [*command, "verify-atlas-studies", *args], check=True, capture_output=True, text=True
    )
    assert f"export ATLAS_COLLECTIONS='{expected}'\n" in done.stdout + done.stderr
