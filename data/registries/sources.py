"""Pinned public facility files. Stream hashes on unpacked provider bytes, retain compression."""

import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

MANIFEST = Path(__file__).with_name("inputs.json")


def verify(path, expected):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        if (
            hashlib.file_digest(stream, "sha256").hexdigest() != expected["sha256"]
            or stream.tell() != expected["bytes"]
        ):
            raise ValueError(f"Provider file differs from pinned edition: {path.name}")
    return path


def install(raw, target, expected):
    if target.exists():
        return verify(target, expected)
    if target.suffix == ".gz":
        with TemporaryDirectory(dir=target.parent) as folder:
            packed = Path(folder) / target.name
            with (
                raw.open("rb") as src,
                gzip.GzipFile(filename=str(packed), mode="wb", mtime=0, compresslevel=5) as dst,
            ):
                shutil.copyfileobj(src, dst, 2 << 20)
            target.hardlink_to(verify(packed, expected))
    else:
        target.hardlink_to(verify(raw, expected))
    return target


def files(root, fetch=False):
    manifest = json.loads(MANIFEST.read_text())
    result = {}
    for name, entry in manifest.items():
        target = root / name
        if fetch and not target.exists():
            root.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=root) as tmp:
                raw = Path(tmp) / "source"
                subprocess.run(
                    [
                        "curl",
                        "--fail",
                        "--silent",
                        "--show-error",
                        "--location",
                        "--max-time",
                        "1800",
                        "--retry",
                        "2",
                        "--max-filesize",
                        str(entry["bytes"]),
                        "--proto",
                        "=https",
                        "-o",
                        str(raw),
                        entry["url"],
                    ],
                    check=True,
                )
                result[name] = install(raw, target, entry)
        else:
            result[name] = verify(target, entry)
    if not result:
        raise ValueError("No pinned sources")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    print("Verified files", len(files(args.root, args.fetch)))
