"""Build only missing DuckDB objects, in dependency order, on local disk."""

import errno
import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass
from graphlib import TopologicalSorter
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from data.marts import (
    FORMAT,
    attach,
    checked,
    connect,
    contents,
    digest,
    fingerprint,
    identifier,
    location,
    lock_path,
    receipt,
)


@dataclass(frozen=True)
class Node:
    name: str
    sql: str
    inputs: dict
    bind: Callable
    parents: tuple[str, ...] = ()


def loader_digest(*modules):
    """Include the reader code in the recipe, independently of analysis code."""
    return digest(b"\0".join(Path(m.__file__).read_bytes() for m in modules))


def plan(nodes):
    by_name = {}
    for node in nodes:
        identifier(node.name)
        if node.name in by_name or node.name in {"main", "memory", "temp", "output"}:
            raise ValueError(f"Repeated or reserved node {node.name}")
        by_name[node.name] = node
    if not nodes or any(set(n.parents) - by_name.keys() for n in nodes):
        raise ValueError("Empty DAG or missing parent")
    graph = TopologicalSorter({n.name: n.parents for n in nodes})
    recipes = {}
    for name in graph.static_order():
        node = by_name[name]
        inputs = dict(node.inputs)
        if "loader_sha256" not in inputs:
            # Self-contained bindings can use their own source. Bindings with
            # shared helpers declare a digest covering those modules too.
            inputs["loader_sha256"] = digest(inspect.getsource(node.bind).encode())
        recipe = {
            "name": name,
            "engine": duckdb.__version__,
            "inputs": inputs,
            "sql_sha256": digest(node.sql.encode()),
            "parents": {p: recipes[p]["key"] for p in node.parents},
        }
        recipes[name] = {**recipe, "key": fingerprint([FORMAT, recipe])}
    return recipes


def materialize(node, recipe, root, source, expected):
    folder = location(root, recipe["key"])
    folder.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "complete"
        stage.mkdir(mode=0o700)
        path = stage / "data.duckdb"
        with connect() as db:
            for alias, key in recipe["parents"].items():
                attach(db, location(root, key) / "data.duckdb", alias)
            node.bind(db, source, node.inputs)
            attach(db, path, "output", writable=True)
            db.execute(node.sql)
            db.execute("CHECKPOINT output")
        with connect() as db:
            attach(db, path, "output")
            db.execute("SET enable_external_access = false")
            record = {**recipe, "tables": contents(db, "output")}
        if expected is not None and record != expected:
            raise ValueError(f"{node.name} differs from the pinned tables")
        path.chmod(0o400)
        (stage / "receipt.json").write_text(json.dumps(receipt(path, record)) + "\n")
        try:
            stage.rename(folder)
        except OSError as error:
            # A concurrent builder may have completed the same immutable object.
            if error.errno not in {errno.EEXIST, errno.ENOTEMPTY}:
                raise
            checked(folder, expected=record)
    return record


def build(name, root, source, nodes, variables, *, expected=None):
    """A changed recipe requires a new lock. Existing versions stay queryable."""
    lock_path(name)
    recipes = plan(nodes)
    spec = {"format": FORMAT, "name": name, "variables": variables, "nodes": {}}
    if expected is not None:
        frozen = {
            k: {a: b for a, b in v.items() if a != "tables"} for k, v in expected["nodes"].items()
        }
        if {**spec, "nodes": recipes} != {**expected, "nodes": frozen}:
            raise ValueError("Recipe changed. Use its pinned Git tree or draft a new version.")
    by_name = {n.name: n for n in nodes}
    exposed = set()
    for alias, recipe in recipes.items():
        target = expected["nodes"][alias] if expected is not None else None
        folder = location(root, recipe["key"])
        cached = folder.exists()
        if cached:
            record = checked(folder, expected=target)
            if record != {**recipe, "tables": record["tables"]}:
                raise ValueError(f"Wrong recipe for {alias}")
        else:
            if source is None:
                raise ValueError(f"Missing {alias}. Supply its source warehouse to build.")
            record = materialize(by_name[alias], recipe, root, source, target)
        if exposed.intersection(record["tables"]):
            raise ValueError(f"Ambiguous table names in {alias}")
        exposed.update(record["tables"])
        spec["nodes"][alias] = record
        print(
            "reuse" if cached else "built",
            alias,
            recipe["key"][:12],
            (folder / "data.duckdb").stat().st_size,
            "bytes",
            flush=True,
        )
    return spec
