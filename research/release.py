"""Run a named check with its original Git tree and exact saved inputs."""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from archive_pin import save

ROOT = Path(__file__).resolve().parents[1]


def path_for(root, name):
    if not re.fullmatch(r"[a-z][a-z0-9-]*-v[1-9][0-9]*", name):
        raise ValueError("Expected a release name like lab-v1")
    return root / "releases" / f"{name}.json"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def selected(files, prefixes):
    """A check can name an exact file or a complete folder in the saved set."""
    names = set()
    for prefix in prefixes:
        matches = {p for p in files if p == prefix or p.startswith(prefix + "/")}
        if not matches:
            raise ValueError(f"No inputs for {prefix}")
        names.update(matches)
    return sorted(names)


def validate(lock):
    if lock["format"] != 1 or not re.fullmatch("[0-9a-f]{40}", lock["commit"]):
        raise ValueError("Expected a full release commit")
    files = lock["files"]
    for name, digest in files.items():
        if (
            not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", name)
            or ".." in Path(name).parts
            or str(Path(name)) != name
            or not re.fullmatch("[0-9a-f]{64}", digest)
        ):
            raise ValueError(f"Invalid input reference {name}")
    used = set()
    if not lock["checks"]:
        raise ValueError("No replay checks")
    for check, prefixes in lock["checks"].items():
        if not re.fullmatch("[a-z][a-z0-9-]*", check):
            raise ValueError("Invalid check name")
        if prefixes == "external":
            continue
        if not isinstance(prefixes, list):
            raise ValueError(f"Expected input paths for {check}")
        used.update(selected(files, prefixes))
    if used != set(files):
        raise ValueError("Unused saved inputs")
    return lock


def object_path(root, digest):
    return root / ".local/releases/sha256" / digest


@contextmanager
def snapshot(root, commit):
    """Use the same trusted Git tree for preflight and replay."""
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=root).returncode:
        raise ValueError(f"Missing history for {commit}. Fetch the full trusted branch.")
    tree = subprocess.check_output(["git", "archive", "--format=tar", commit], cwd=root)
    scratch = root / ".local/tmp"
    scratch.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="replay-", dir=scratch) as directory:
        work = Path(directory)
        with tarfile.open(fileobj=io.BytesIO(tree)) as archive:
            archive.extractall(work, filter="data")
        if not (work / "justfile").is_file():
            raise ValueError("Release tree lacks a justfile")
        yield work


def preflight(root, lock):
    """Ask just to validate names, arguments and dependencies without running a recipe."""
    with snapshot(root, lock["commit"]) as work:
        for check, sources in lock["checks"].items():
            command = ["just", "--justfile", str(work / "justfile"), "--dry-run", f"verify-{check}"]
            if sources == "external":
                command.append(str(work / "input"))
            result = subprocess.run(command, capture_output=True, cwd=work)
            if result.returncode or not (result.stdout + result.stderr).strip():
                raise ValueError(f"Missing, invalid or empty verify-{check} at {lock['commit']}")
            if sources and not (work / "uv.lock").is_file():
                raise ValueError("Replay with private inputs needs a uv.lock")


def manifests(root):
    paths = sorted((root / "releases").glob("*.json"))
    if not paths:
        raise ValueError("No named releases found")
    for path in paths:
        yield path.stem, validate(json.loads(path_for(root, path.stem).read_bytes()))


def inventory(root):
    for version, lock in manifests(root):
        preflight(root, lock)
        print(f"{version} · {lock['commit'][:12]} · {len(lock['files'])} pinned files")
        for name, inputs in lock["checks"].items():
            needed = " INPUT_DIR" if inputs == "external" else ""
            if inputs and not needed:
                needed = f"  # {len(selected(lock['files'], inputs))} saved files"
            print(f"  just replay {version} {name}{needed}")


def verify_archive(root, store):
    """Check one store in isolation, even if replay could use a working copy."""
    owners = {}
    releases = external = 0
    for version, lock in manifests(root):
        releases += 1
        external += sum(inputs == "external" for inputs in lock["checks"].values())
        for name, digest in lock["files"].items():
            owners.setdefault(digest, []).append(f"{version}/{name}")
    if not owners:
        raise ValueError("No saved inputs in the release manifests")
    if store.is_symlink() or not store.is_dir():
        raise ValueError(f"Expected a directory of saved inputs at {store} without a symlink")

    failed = 0
    for digest, references in sorted(owners.items()):
        path = store / digest
        if path.is_symlink() or not path.is_file():
            problem = "Missing or not a regular file"
        elif sha256(path) != digest:
            problem = "Wrong digest"
        else:
            continue
        failed += 1
        print(f"{problem} · {digest} · {', '.join(references)}")
    verified = len(owners) - failed
    print(f"{verified}/{len(owners)} distinct inputs verified across {releases} releases")
    print(f"No replays run. Inputs for {external} external checks were excluded.")
    if failed:
        raise ValueError(f"Archive has {failed} missing or damaged objects")


def pin(root, name, spec, commit="HEAD"):
    """Freeze small extracts once, even when several checks or releases share them."""
    path = path_for(root, name)
    if path.exists():
        raise ValueError(f"{name} exists. Choose a new version.")
    revision = (
        subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", commit + "^{commit}"], cwd=root
        )
        .decode()
        .strip()
    )
    lock = validate(
        {
            "format": 1,
            "commit": revision,
            "checks": spec["checks"],
            "files": dict.fromkeys(spec["files"], "0" * 64),
        }
    )
    preflight(root, lock)
    for item in sorted(lock["files"]):
        source = root / ".local" / item
        digest = sha256(source)
        target = object_path(root, digest)
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not target.exists():
            with TemporaryDirectory(dir=target.parent) as directory:
                tmp = Path(directory) / "data"
                shutil.copyfile(source, tmp)
                tmp.chmod(0o400)
                if sha256(tmp) != digest:
                    raise ValueError(f"Input changed while copying {item}")
                os.link(tmp, target)
        if sha256(target) != digest:
            raise ValueError(f"Damaged saved input for {item}")
        lock["files"][item] = digest
    path.parent.mkdir(exist_ok=True)
    save(path, (json.dumps(lock, indent=2, sort_keys=True) + "\n").encode())
    return lock


def replay(root, name, check, external=None):
    lock = validate(json.loads(path_for(root, name).read_bytes()))
    if check not in lock["checks"]:
        raise ValueError(f"Choose one of {', '.join(lock['checks'])}")
    prefixes = lock["checks"][check]
    if (prefixes == "external") != bool(external):
        raise ValueError("Supply a data directory only for an external check")
    inputs = [] if external else selected(lock["files"], prefixes)
    commit = lock["commit"]
    print(f"{name} · {commit} · verify-{check} · {len(inputs)} saved inputs", flush=True)
    with snapshot(root, commit) as work:
        for item in inputs:
            digest = lock["files"][item]
            source = object_path(root, digest)
            if not source.exists():
                source = root / ".local" / item
            target = work / ".local" / item
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source, target)
            if sha256(target) != digest:
                raise ValueError(f"Changed saved input {item}")
        env = os.environ.copy()
        for key in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH", "PYTHONHOME"):
            env.pop(key, None)
        env.update(UV_OFFLINE="1", UV_NO_DEV="1", PYTHONNOUSERSITE="1")
        # A Git archive has no index. Reproduce its public file list from the same revision.
        env["RESEARCH_LAB_REPLAY_COMMIT"] = commit
        if inputs or external:
            subprocess.run(
                ["uv", "sync", "--locked", "--offline", "--no-dev"], cwd=work, env=env, check=True
            )
            env["PATH"] = str(work / ".venv/bin") + os.pathsep + env["PATH"]
        command = ["just", "--justfile", str(work / "justfile"), f"verify-{check}"]
        if external:
            command.append(str(Path(external).resolve(strict=True)))
        subprocess.run(command, cwd=work, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="Check release commands without opening any private data")
    archive = actions.add_parser("verify-archive", help="Hash the saved inputs in one directory")
    archive.add_argument("store", type=Path)
    record = actions.add_parser("pin")
    record.add_argument("name")
    record.add_argument("spec", type=Path)
    record.add_argument("--commit", default="HEAD")
    run = actions.add_parser("replay")
    run.add_argument("name")
    run.add_argument("check", nargs="?", default="public")
    run.add_argument("external", nargs="?")
    args = parser.parse_args()
    if args.action == "list":
        inventory(ROOT)
    elif args.action == "verify-archive":
        verify_archive(ROOT, args.store)
    elif args.action == "pin":
        lock = pin(ROOT, args.name, json.loads(args.spec.read_bytes()), args.commit)
        print(f"Pinned {len(lock['checks'])} checks and {len(lock['files'])} saved files.")
    else:
        replay(ROOT, args.name, args.check, args.external)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None
