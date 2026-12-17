"""Rebuild all results from local study inputs. No database or network required."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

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


def rebuild(folder, check):
    missing = [name for name in NEEDED if not (folder / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing study inputs: " + ", ".join(missing))

    def run(script, *args):
        print(script, flush=True)
        subprocess.run([sys.executable, str(HERE / f"{script}.py"), *args], check=True)

    for script in ("trec_source", "replay", "recovery", "context_value"):
        run(script, folder / "trec")
    run("full_text", folder / "ei")
    for script in ("retrieval", "frontier", "borrowing", "audit"):
        run(script, folder)
    run("atlas", folder, folder / "artifacts/index.html")
    if check:
        expected = json.loads((HERE / "results.json").read_bytes())
        actual = json.loads((folder / "summary.json").read_bytes())
        different = sorted(
            k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)
        )
        if different or not actual:
            raise ValueError(f"Summary differs. Review sections {different}")
        print(f"All {len(expected)} sections match the reference run.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Require the reference inputs and results"
    )
    args = parser.parse_args()
    rebuild(args.folder, args.check)
