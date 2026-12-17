"""Increment an R2 snapshot without a local catalog or retained data files."""

from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory

from .acquire import NLM, plan
from .snapshot import PART_FILES, assemble, name, validate
from .stage import RECIPE
from .storage import LIMIT, publish_snapshot, required, snapshot_objects

RAM = Path("/dev/shm")


def refresh(store, scope, workers):
    parent = store.manifest(store.latest(scope))
    if parent["recipe"] != RECIPE:
        raise ValueError("Parser changed. Use a fresh warehouse root for a rebuild.")
    client = NLM()
    files = plan(client.discover(), scope == "sample", parent)
    if required(snapshot_objects(parent), store.inventory(), LIMIT):
        raise ValueError("Missing published R2 data. Repair the parent before refreshing.")
    if not files:
        print(f"Unchanged {name(parent)}, 0 new files")
        return parent

    # Only new XML and Arrow/Parquet intermediates need file paths. Keep one
    # compaction group in Linux shared memory and release it after publication.
    for group in batched(files, PART_FILES):
        with TemporaryDirectory(dir=RAM, prefix="pubmed-") as directory:
            root = Path(directory)
            added = [client.fetch(root, file)[0] for file in group]
            validate([*parent["sources"], *added], scope == "sample")
            candidate = assemble(root, scope, added, parent, workers, store=store)
            publish_snapshot(root, candidate, store, workers, remote_parent=True)
            parent = candidate
    return parent
