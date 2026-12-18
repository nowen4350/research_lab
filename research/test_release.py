"""Exercise old and new recipes in a small real Git repository."""

import json
import subprocess

import pytest
import release


def git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True)


def commit(repo):
    git(repo, "add", "justfile", "study.sql", "helper.py", "uv.lock", "pyproject.toml")
    git(repo, "-c", "user.name=Lab", "-c", "user.email=test@example.org", "commit", "-qm", "run")


def test_sql_helper_and_data_change_together(tmp_path):
    git(tmp_path, "init", "-q")
    spec = {"checks": {"example": ["study"]}, "files": ["study/a.txt"]}
    source = tmp_path / ".local/study/a.txt"
    source.parent.mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname="example"\nversion="1"\nrequires-python=">=3.12"\n'
    )
    subprocess.run(["uv", "lock", "--offline"], cwd=tmp_path, check=True)
    for version in ("demo-v1", "demo-v2"):
        source.write_text(version)
        (tmp_path / "study.sql").write_text(f"SELECT '{version}'")
        (tmp_path / "helper.py").write_text(
            "from pathlib import Path\nimport sqlite3\n"
            "db = sqlite3.connect(':memory:')\n"
            "value = db.execute(Path('study.sql').read_text()).fetchone()[0]\n"
            f"assert value == Path('.local/study/a.txt').read_text() == '{version}'\n"
            "Path('.local/study/a.txt').write_text('scratch')\n"
        )
        (tmp_path / "justfile").write_text("verify-example:\n    python3 helper.py\n")
        commit(tmp_path)
        lock = release.pin(tmp_path, version, spec)
    (tmp_path / "helper.py").write_text("raise RuntimeError('unreleased helper')")
    (tmp_path / "justfile").write_text("verify-example:\n    false\n")
    for version in ("demo-v1", "demo-v2"):
        release.replay(tmp_path, version, "example")
    assert source.read_text() == "demo-v2"
    with pytest.raises(ValueError, match="exists"):
        release.pin(tmp_path, "demo-v1", spec)
    # Another checkout may only have the named inputs, with no sealed cache.
    release.object_path(tmp_path, lock["files"]["study/a.txt"]).unlink()
    release.replay(tmp_path, "demo-v2", "example")
    source.write_text("changed")
    with pytest.raises(ValueError, match="Changed saved input"):
        release.replay(tmp_path, "demo-v2", "example")


@pytest.mark.parametrize("name", ["old", "../study-v1", "v-0", "study-v0"])
def test_names_are_versioned(tmp_path, name):
    with pytest.raises(ValueError, match="name"):
        release.path_for(tmp_path, name)


def test_release_inputs_are_explicit_and_relative():
    lock = {
        "format": 1,
        "commit": "0" * 40,
        "checks": {"one": ["study"]},
        "files": {"study/sub/../a": "a" * 64},
    }
    with pytest.raises(ValueError, match="Invalid input"):
        release.validate(lock)
    lock["files"] = {"study2/sub/file": "a" * 64}
    with pytest.raises(ValueError, match="No inputs"):
        release.validate(lock)
    lock["checks"] = {"one": []}
    with pytest.raises(ValueError, match="Unused"):
        release.validate(lock)
    lock["checks"] = {}
    with pytest.raises(ValueError, match="No replay checks"):
        release.validate(lock)


def test_catalog_is_well_formed():
    files = sorted((release.ROOT / "releases").glob("*.json"))
    assert files
    for path in files:
        assert path == release.path_for(release.ROOT, path.stem)
        release.validate(json.loads(path.read_bytes()))
