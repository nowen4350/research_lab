"""Check indexed paths against the project's ignore rules, including forced additions."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def audit(root):
    def paths(*options):
        raw = subprocess.check_output(["git", "ls-files", "--cached", "-z", *options], cwd=root)
        return raw.split(b"\0")[:-1]

    indexed = paths()
    if not indexed:
        raise ValueError("Empty Git index. No files checked.")
    ignored = paths("--ignored", "--exclude-per-directory=.gitignore")
    if ignored:
        names = "\n".join(f"  {path.decode(errors='replace')!r}" for path in ignored)
        raise ValueError(f"Review {len(ignored)} ignored paths in the Git index\n{names}")
    removed_or_changed = subprocess.check_output(
        [
            "git",
            "diff",
            "--cached",
            "--no-renames",
            "--name-only",
            "--diff-filter=MDT",
            "--",
            "releases/*.json",
            "data/*-v[0-9]*.json",
            "research/*-v[0-9]*.json",
        ],
        cwd=root,
    )
    if removed_or_changed:
        raise ValueError("Keep published releases intact. Add a new version instead.")
    return len(indexed)


if __name__ == "__main__":
    try:
        print(f"Checked {audit(ROOT)} indexed paths against repository ignore rules.")
    except ValueError as error:
        raise SystemExit(str(error)) from None
