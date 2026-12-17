"""Overlap initial parsing or raw archival with a one-off fetch on the same volume."""

import argparse
import fcntl
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import batched
from multiprocessing import get_context
from pathlib import Path

from .acquire import NLM, checksum
from .stage import stage_one
from .storage import LIMIT, R2, raw_objects, required, safe_error, transfer


def ready(root, files):
    for file in files:
        path = root / "raw" / file.path
        deadline = time.monotonic() + 900
        while not path.exists():
            if time.monotonic() > deadline:
                raise TimeoutError(f"Waiting for {file.name}. Check the download log.")
            time.sleep(2)
        yield {
            "section": file.section,
            "name": file.name,
            "md5": checksum(file, Path(str(path) + ".md5").read_bytes()),
            "size": path.stat().st_size,
        }


def warm(root, files, workers):
    total = hits = 0
    start = time.monotonic()
    pending = {}
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("forkserver")) as pool:
        for i, row in enumerate(ready(root, files), 1):
            pending[i] = pool.submit(stage_one, root, row)
            while len(pending) >= 2 * workers or (pending and i == len(files)):
                n = next(iter(pending))
                rec = pending.pop(n).result()
                hits += rec.cached
                total += rec.rows
                print(
                    f"{n}/{len(files)} {rec.name} {rec.rows} events {rec.bytes} bytes "
                    f"{total} cumulative {hits} cached {time.monotonic() - start:.1f}s",
                    flush=True,
                )


def archive(root, files, workers):
    store = R2()
    for group in batched(ready(root, files), 24):
        with (root / ".writer.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            todo = required(raw_objects(group), store.inventory(), LIMIT)
            transfer(store, root, todo, workers)
        print(f"Archived through {group[-1]['name']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    try:
        run = archive if args.archive else warm
        run(args.root.resolve(), NLM().discover(), args.workers)
    except Exception as exc:
        raise SystemExit(safe_error(exc)) from None
