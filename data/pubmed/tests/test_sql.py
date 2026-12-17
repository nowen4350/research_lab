import os
import subprocess
from pathlib import Path

import pytest

SQL = Path(__file__).parents[1] / "sql"


@pytest.fixture
def invoke(tmp_path):
    # Record the Python argument vector and stdin without opening any storage.
    runner = tmp_path / "python"
    runner.write_text('#!/bin/sh\necho "PUBMED_MEMORY_GIB=$PUBMED_MEMORY_GIB $*"\ncat\n')
    runner.chmod(0o700)

    def run(*args, text="SELECT 1"):
        return subprocess.run(
            [SQL, *args],
            input=text,
            text=True,
            capture_output=True,
            timeout=5,
            env={**os.environ, "PYTHON": str(runner), "PUBMED_ROOT": "example with spaces"},
        )

    return run


@pytest.mark.parametrize("args", [(), ("--local",), ("--sample", "--memory-gib", "8")])
def test_native_default_and_stdin(invoke, args):
    result = invoke(*args)
    assert result.returncode == 0
    assert "--root example with spaces" in result.stdout and "--native" in result.stdout
    assert result.stdout.endswith("\nSELECT 1")
    if "--sample" in args:
        assert "PUBMED_MEMORY_GIB=8" in result.stdout and "--sample" in result.stdout


@pytest.mark.parametrize(
    "args",
    [
        ("--remote",),
        ("--catalog",),
        ("--scratch", "--days", "7"),
        ("--snapshot", "full-pubmed26n0001-0123456789abcdef"),
    ],
)
def test_explicit_r2(invoke, args):
    result = invoke(*args, "select 2")
    assert result.returncode == 0
    assert "--root" not in result.stdout and "--native" not in result.stdout
    assert result.stdout.endswith("\nselect 2\n")
    if args[0] != "--remote":
        assert " ".join(args) in result.stdout


def test_parquet_option(invoke):
    result = invoke("--parquet")
    assert result.returncode == 0
    assert "--root example with spaces" in result.stdout and "--native" not in result.stdout


def test_cca_stays_local(invoke):
    result = invoke("--cca")
    assert result.returncode == 0
    assert "--root example with spaces" in result.stdout and "query --cca" in result.stdout
    for other in ("--sample", "--remote", "--scratch", "--catalog", "--local"):
        rejected = invoke("--cca", other)
        assert rejected.returncode == 2 and not rejected.stdout


@pytest.mark.parametrize(
    "args", [("--local", "--catalog"), ("--local", "--scratch"), ("--parquet", "--remote")]
)
def test_conflicting_flags_never_start_python(invoke, args):
    result = invoke(*args)
    assert result.returncode == 2 and result.stdout == ""
