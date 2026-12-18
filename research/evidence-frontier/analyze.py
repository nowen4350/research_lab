"""Rebuild all results from local study inputs. No database or network required."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from full_text import ARCHIVE
from trec_source import HASHES

HERE = Path(__file__).parent
NEEDED = (
    "cohort.jsonl.gz",
    "neighbors.jsonl.gz",
    "registry/snapshot.json",
    "registry/mentions.json",
    "trec/judged.jsonl.gz",
    "ei/sources.jsonl.gz",
    "ei/" + ARCHIVE,
    *("trec/" + name for name in HASHES),
)


def analyze(folder, *, quiet=False):
    def run(script, *args):
        if not quiet:
            print(script, flush=True)
        subprocess.run(
            [sys.executable, str(HERE / f"{script}.py"), *args],
            check=True,
            stdout=subprocess.DEVNULL if quiet else None,
        )

    for script in ("trec_source", "replay", "recovery", "context_value"):
        run(script, folder / "trec")
    run("full_text", folder / "ei")
    for script in ("retrieval", "frontier", "borrowing", "audit"):
        run(script, folder)
    run("atlas", folder, folder / "artifacts/index.html")


def rebuild(folder, check):
    missing = [name for name in NEEDED if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing study inputs: " + ", ".join(missing))
    if not check:
        analyze(folder)
        return

    # Running a check should neither overwrite a prior analysis nor accept its
    # stale output. Link only the inputs. They can exceed 150 MB for this study.
    with TemporaryDirectory(prefix="evidence-check-") as tmp:
        replay = Path(tmp)
        for name in NEEDED:
            target = replay / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to((folder / name).resolve(strict=True))
        analyze(replay, quiet=True)
        actual = json.loads((replay / "summary.json").read_bytes())
    expected = json.loads((HERE / "results.json").read_bytes())
    missing_key = object()
    different = sorted(
        k
        for k in expected.keys() | actual.keys()
        if expected.get(k, missing_key) != actual.get(k, missing_key)
    )
    if different or not actual:
        raise ValueError(f"Summary differs. Review sections {different}")
    print(f"All {len(expected)} sections match the reference run.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Replay in temporary storage and verify each section"
    )
    args = parser.parse_args()
    rebuild(args.folder, args.check)
