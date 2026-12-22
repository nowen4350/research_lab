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
    # Check edits before staging and after local commits as well as the index.
    comparisons = [[], ["--cached"]]
    base = subprocess.run(
        ["git", "merge-base", "HEAD", "@{upstream}"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if base.returncode == 0:
        comparisons.append(["--cached", base.stdout.strip()])
    protected = [
        "releases/*.json",
        "data/*-v[0-9]*.json",
        "research/*-v[0-9]*.json",
        "research/*/lock.json",
        "research/*-lock.json",
        "research/*/protocol.md",
        "research/*-protocol.md",
    ]
    for compare in comparisons:
        changes = subprocess.check_output(
            [
                "git",
                "diff",
                *compare,
                "--no-renames",
                "--name-only",
                "--diff-filter=MDT",
                "--",
                *protected,
            ],
            cwd=root,
            text=True,
        )
        if changes:
            raise ValueError(
                "Keep published releases, locks and protocols intact. "
                f"Add a new version instead.\n{changes}"
            )
    return len(indexed)


if __name__ == "__main__":
    try:
        print(f"Checked {audit(ROOT)} indexed paths against repository ignore rules.")
    except ValueError as error:
        raise SystemExit(str(error)) from None
