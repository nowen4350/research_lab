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
    release.inventory(tmp_path)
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


def test_preflight_uses_the_pinned_commands_and_rejects_wrong_input_shape(tmp_path, capsys):
    git(tmp_path, "init", "-q")
    with pytest.raises(ValueError, match="No named releases"):
        release.inventory(tmp_path)
    for item in ("study.sql", "helper.py", "uv.lock", "pyproject.toml"):
        (tmp_path / item).touch()
    (tmp_path / "justfile").write_text(
        "verify-one:\n    touch should-not-execute\n"
        "verify-two root:\n    echo {{root}}\n"
        "verify-empty:\n"
    )
    commit(tmp_path)
    for name, inputs in (("missing", []), ("empty", []), ("one", "external"), ("two", [])):
        spec = {"checks": {name: inputs}, "files": []}
        with pytest.raises(ValueError, match=f"verify-{name}"):
            release.pin(tmp_path, "sample-v1", spec)
        assert not release.path_for(tmp_path, "sample-v1").exists()
    spec = {"checks": {"one": [], "two": "external"}, "files": []}
    release.pin(tmp_path, "sample-v1", spec)
    (tmp_path / "justfile").unlink()
    release.inventory(tmp_path)
    out = capsys.readouterr().out
    assert "just replay sample-v1 two INPUT_DIR" in out and "just replay sample-v1 one" in out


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


def test_archive_checks_one_store_and_reports_every_affected_release(tmp_path, capsys):
    store = tmp_path / "restored inputs"
    store.mkdir()
    (tmp_path / "releases").mkdir()
    saved = tmp_path / ".local/study"
    saved.mkdir(parents=True)
    files = {}
    for name in ("a", "b", "c"):
        (saved / name).write_text(name)
        files[f"study/{name}"] = release.sha256(saved / name)
    for version in ("demo-v1", "demo-v2"):
        lock = {
            "format": 1,
            "commit": "0" * 40,
            "checks": {"study": ["study"], "warehouse": "external"},
            "files": files,
        }
        release.path_for(tmp_path, version).write_text(json.dumps(lock))

    # The working inputs are intact. None should rescue a damaged independent copy.
    (store / files["study/a"]).write_text("changed")
    (store / files["study/b"]).symlink_to(saved / "b")
    with pytest.raises(ValueError, match="3 missing or damaged"):
        release.verify_archive(tmp_path, store)
    out = capsys.readouterr().out
    assert "Wrong digest" in out
    for name, digest in files.items():
        assert out.count(digest) == 1
        assert f"demo-v1/{name}" in out and f"demo-v2/{name}" in out
    assert not (store / files["study/c"]).exists()
    assert (store / files["study/a"]).read_text() == "changed"
    (store / files["study/b"]).unlink()
    for name, digest in files.items():
        (store / digest).write_bytes((tmp_path / ".local" / name).read_bytes())
    release.verify_archive(tmp_path, store)
    out = capsys.readouterr().out
    assert "3/3 distinct inputs verified across 2 releases" in out
    assert "2 external checks" in out


def test_archive_requires_saved_inputs(tmp_path):
    (tmp_path / "releases").mkdir()
    with pytest.raises(ValueError, match="No named releases"):
        release.verify_archive(tmp_path, tmp_path)
    lock = {"format": 1, "commit": "0" * 40, "checks": {"one": []}, "files": {}}
    release.path_for(tmp_path, "demo-v1").write_text(json.dumps(lock))
    with pytest.raises(ValueError, match="No saved inputs"):
        release.verify_archive(tmp_path, tmp_path)
