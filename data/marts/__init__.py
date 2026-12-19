"""Small immutable DuckDB inputs shared by SQL studies."""

import hashlib
import json
import re
from contextlib import contextmanager
from pathlib import Path

import duckdb

LOCKS = Path(__file__).with_name("locks")
FORMAT = 1


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def identifier(name):
    if not re.fullmatch("[a-z][a-z0-9_]*", name):
        raise ValueError(f"Invalid SQL identifier {name!r}")
    return f'"{name}"'


def lock_path(name):
    if not re.fullmatch("[a-z][a-z0-9-]*-v[1-9][0-9]*", name):
        raise ValueError("Choose a versioned name such as stats-v1")
    return LOCKS / f"{name}.json"


def read_lock(name):
    spec = json.loads(lock_path(name).read_bytes())
    if spec["name"] != name or spec["format"] != FORMAT or not spec["nodes"]:
        raise ValueError(f"Invalid mart lock for {name}")
    for alias, node in spec["nodes"].items():
        identifier(alias)
        recipe = {k: v for k, v in node.items() if k not in {"key", "tables"}}
        if (
            alias != node["name"]
            or not node["tables"]
            or node["key"] != fingerprint([FORMAT, recipe])
        ):
            raise ValueError(f"Inconsistent recipe for {alias}")
        for parent, key in node["parents"].items():
            if parent not in spec["nodes"] or spec["nodes"][parent]["key"] != key:
                raise ValueError(f"Wrong parent for {alias}")
    return spec


def location(root, key):
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Invalid mart key")
    return Path(root) / "objects" / key


def files(name):
    """Exact relative paths for moving one version without copying the whole cache."""
    for node in read_lock(name)["nodes"].values():
        for filename in ("data.duckdb", "receipt.json"):
            yield location(".", node["key"]) / filename


def connect():
    return duckdb.connect(config={"threads": 3, "memory_limit": "4GiB", "temp_directory": ""})


def attach(db, path, name, *, writable=False):
    quoted = str(path.resolve(strict=not writable)).replace("'", "''")
    mode = "" if writable else " (READ_ONLY)"
    db.execute(f"ATTACH '{quoted}' AS {identifier(name)}{mode}")


def contents(db, alias):
    """Hash schema and unordered row multisets, preserving nulls and duplicates."""
    rows = db.execute(
        """SELECT table_schema, table_name, table_type FROM information_schema.tables
           WHERE table_catalog = ? ORDER BY table_name""",
        [alias],
    ).fetchall()
    if not rows or any(schema != "main" or kind != "BASE TABLE" for schema, _, kind in rows):
        raise ValueError(f"{alias} must contain native tables only")
    tables = {}
    for _, name, _ in rows:
        table = f"{identifier(alias)}.main.{identifier(name)}"
        columns = [[c, t] for c, t, *_ in db.execute(f"DESCRIBE {table}").fetchall()]
        count, checksum = db.execute(f"""
            SELECT count(*), sha256(string_agg(h, '' ORDER BY h))
            FROM (SELECT sha256(to_json(r)) AS h FROM {table} r)
        """).fetchall()[0]
        if not count:
            raise ValueError(f"Empty table {table}")
        tables[name] = {"columns": columns, "rows": count, "sha256": checksum}
    return tables


def receipt(path, node):
    with path.open("rb") as data:
        checksum = hashlib.file_digest(data, "sha256").hexdigest()
    return {"node": node, "bytes": path.stat().st_size, "sha256": checksum}


def checked(folder, *, expected=None):
    path = folder / "data.duckdb"
    record = json.loads((folder / "receipt.json").read_bytes())
    node = record["node"]
    if expected is not None and node != expected:
        raise ValueError(f"Wrong version in {folder}")
    if path.with_suffix(".duckdb.wal").exists() or receipt(path, node) != record:
        raise ValueError(f"Unfinished or changed DuckDB file in {folder}")
    return node


@contextmanager
def open_mart(name, root, *, deep=False):
    """Open a pinned bundle without loading its producers or touching the source warehouse."""
    spec = read_lock(name)
    with connect() as db:
        for alias, node in spec["nodes"].items():
            folder = location(root, node["key"])
            checked(folder, expected=node)
            attach(db, folder / "data.duckdb", alias)
        db.execute("SET enable_external_access = false")
        db.execute("SET lock_configuration = true")
        for alias, node in spec["nodes"].items():
            if deep and contents(db, alias) != node["tables"]:
                raise ValueError(f"Changed table contents in {alias}")
            for table in node["tables"]:
                quoted = identifier(table)
                db.execute(
                    f"CREATE TEMP VIEW {quoted} AS SELECT * FROM {identifier(alias)}.main.{quoted}"
                )
        for variable, value in spec["variables"].items():
            db.execute(f"SET VARIABLE {identifier(variable)} = ?", [value])
        yield db


def select(db, sql):
    expressions = db.extract_statements(sql)
    if len(expressions) != 1 or expressions[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Supply a single SELECT or WITH query")
    return db.sql(sql)


def query(db, sql):
    select(db, sql).show(max_rows=100, max_width=240)
