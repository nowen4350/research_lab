"""Keep a verified, compressed copy of the pinned Markdown files for offline DuckDB scans."""

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from boto3.s3.transfer import TransferConfig
from botocore.exceptions import BotoCoreError, ClientError
from text_archive import DEFAULT, HERE, PREFIX, checked_locator

MIB = 1024**2


def plan(folder, parts):
    """Only accept exact manifest filenames. Check sizes before any network access."""
    files = {}
    for name, info in parts.items():
        path = folder / "papers" / name
        if Path(name).is_absolute() or path.resolve() != folder.resolve() / "papers" / name:
            raise ValueError("Unexpected link in the mirror path")
        if path.exists() and (not path.is_file() or path.stat().st_size != info["bytes"]):
            raise ValueError(f"Conflicting local copy of {name}")
        files[name] = path
    if not files:
        raise ValueError("No papers selected")
    return files


def check_file(path, info):
    if path.stat().st_size != info["bytes"]:
        raise ValueError(f"Unexpected file size for {path.name}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != info["sha256"]:
            raise ValueError(f"Checksum mismatch for {path.name}")


def mirror(folder, parts, *, store=None, rate=12, verify=False):
    files = plan(folder, parts)
    missing = {k for k, path in files.items() if not path.exists()}
    pending = sum(parts[k]["bytes"] for k in missing)
    summary = {
        "files": len(files),
        "bytes": sum(p["bytes"] for p in parts.values()),
        "missing_files": len(missing),
        "missing_bytes": pending,
    }
    if store is None and not verify:
        return summary
    if store is None and missing:
        raise ValueError(f"Missing {len(missing)} compressed files")
    if rate < 1:
        raise ValueError("Use a positive download rate")
    if pending and shutil.disk_usage(folder).free < pending + 2**30:
        raise OSError("Insufficient space for the compressed files")
    # One request stream, no unpacked staging directory or background threads.
    config = TransferConfig(
        preferred_transfer_client="classic",
        use_threads=False,
        max_bandwidth=rate * MIB,
        multipart_threshold=129 * MIB,
        num_download_attempts=5,
    )
    for name, path in files.items():
        if name not in missing:
            check_file(path, parts[name])
    downloaded = total = 0
    print(
        f"Verified {len(files) - len(missing)} cached files, {pending:,} bytes to fetch", flush=True
    )
    for name, path in files.items():
        if name not in missing:
            continue
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as scratch:
            temp = Path(scratch) / "incoming"
            with temp.open("xb") as out:
                store.client.download_fileobj(
                    store.bucket, PREFIX + "papers/" + name, out, Config=config
                )
            check_file(temp, parts[name])
            path.hardlink_to(temp)
        downloaded += 1
        total += parts[name]["bytes"]
        if downloaded % 10 == 0 or downloaded in (1, len(missing)):
            print(
                f"{downloaded}/{len(missing)} downloaded and verified, {total:,} bytes", flush=True
            )
    return {
        "files": len(files),
        "bytes": summary["bytes"],
        "downloaded_bytes": total,
        "verified": len(files),
        "downloaded": downloaded,
    }


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEFAULT)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--download", action="store_true", help="fetch missing compressed files")
    action.add_argument("--check", action="store_true", help="verify every local SHA-256 offline")
    parser.add_argument("--mib-per-second", type=int, default=12)
    args = parser.parse_args()
    folder = args.folder.resolve()
    try:
        parts = checked_locator(folder)["parts"]
        store = None
        if args.download:
            sys.path.insert(0, str(HERE.parent / "pubmed"))
            from warehouse.storage import R2

            store = R2()
        result = mirror(folder, parts, store=store, rate=args.mib_per_second, verify=args.check)
    except (BotoCoreError, ClientError) as exc:
        parser.error(f"R2 transfer failed ({type(exc).__name__}). Rerun to resume.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
