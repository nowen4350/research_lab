"""Verify the earlier partitions of the same mirror, downloading only on request."""

import argparse
import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from data.collections.expansion import MIRROR

PARTS = json.loads(Path(__file__).with_name("history-parts.json").read_text())


def verify(path, expected):
    with path.open("rb") as stream:
        if (
            path.stat().st_size != expected["bytes"]
            or hashlib.file_digest(stream, "sha256").hexdigest() != expected["sha256"]
        ):
            raise ValueError(f"Changed shard {path.name}")


def acquire(root, name, expected, fetch=False):
    if not re.fullmatch(r"202[1-4]-[0-9]{5}\.parquet", name):
        raise ValueError("Unexpected partition")
    path = root / name
    if fetch and not path.exists():
        root.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=root) as tmp:
            part = Path(tmp) / name
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--max-time",
                    "150",
                    "--retry",
                    "4",
                    "--max-filesize",
                    str(expected["bytes"]),
                    "-o",
                    str(part),
                    MIRROR + name,
                ],
                check=True,
            )
            verify(part, expected)
            path.hardlink_to(part)
    else:
        verify(path, expected)
    return str(path)


def files(root, fetch=False):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda name: acquire(root, name, PARTS[name], fetch), PARTS))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    print("Verified shards", len(files(args.root, args.fetch)))
