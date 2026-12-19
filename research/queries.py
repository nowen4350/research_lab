"""Resolve study SQL to a named warehouse version and compare its complete result."""

import argparse
import json
import re
import sys
from pathlib import Path

import duckdb

from data.marts import digest, fingerprint, open_mart, query, select

HERE = Path(__file__).resolve().parent

SOURCES = {"statistical-checks": "full.duckdb", "cholangiocarcinoma": "cholangiocarcinoma.duckdb"}


def plan_file(version):
    if not re.fullmatch("v[1-9][0-9]*", version):
        raise ValueError("Choose a query list version such as v1")
    return f"queries-{version}.json"


def bindings(study, version="v1"):
    directory = HERE / study
    plan = json.loads((directory / plan_file(version)).read_bytes())
    if not plan or any(Path(f).name != f or not f.endswith(".sql") for f in plan):
        raise ValueError(f"Invalid query list in {study}")
    return plan


def registered(path, entry):
    sql = path.read_bytes()
    if digest(sql) != entry["sql_sha256"]:
        raise ValueError(f"{path.name} changed. Review its population or use just sql explicitly.")
    return sql.decode()


def signature(db, sql):
    """Keep the result schema and every duplicate. Tied rows can arrive in either order."""
    relation = select(db, sql)
    columns = list(zip(relation.columns, map(str, relation.types), strict=True))
    rows = sorted(
        digest(json.dumps(row, default=str, allow_nan=False).encode())
        for row in relation.fetchall()
    )
    return {"rows": len(rows), "sha256": fingerprint([columns, rows])}


def reference(study, source, version="v1"):
    """Run the same SQL against the full native input. Emit only counts and hashes."""
    with duckdb.connect(
        str(source / "native" / SOURCES[study]),
        read_only=True,
        config={"threads": 3, "memory_limit": "4GiB", "temp_directory": ""},
    ) as db:
        db.execute("SET enable_external_access = false")
        db.execute("SET lock_configuration = true")
        results = {}
        for file, entry in bindings(study, version).items():
            sql = (HERE / study / file).read_bytes()
            results[file] = {
                "mart": entry["mart"],
                "sql_sha256": digest(sql),
                **signature(db, sql.decode()),
            }
        return results


def check(root, version="v1"):
    studies = sorted(p.parent.name for p in HERE.glob(f"*/{plan_file(version)}"))
    if not studies:
        raise ValueError(f"No registered queries for {version}")
    for study in studies:
        plan = bindings(study, version)
        count = 0
        for name in sorted({x["mart"] for x in plan.values()}):
            with open_mart(name, root, deep=True) as db:
                for file, entry in plan.items():
                    if entry["mart"] != name:
                        continue
                    actual = signature(db, registered(HERE / study / file, entry))
                    if actual != {"rows": entry["rows"], "sha256": entry["sha256"]}:
                        raise ValueError(f"Changed result for {study}/{file} on {name}")
                    count += actual["rows"]
        if not count:
            raise ValueError(f"No results for {study}")
        print(study, len(plan), "queries,", count, "rows verified")


def run(root, path, version="v1"):
    path = path.resolve(strict=True)
    if path.parent.parent != HERE:
        raise ValueError("Choose a registered study query")
    plan = bindings(path.parent.name, version)
    if path.name not in plan:
        raise ValueError("Choose a registered study query")
    sql = registered(path, plan[path.name])
    name = plan[path.name]["mart"]
    print(f"{path.parent.name}/{path.name} uses {name}", file=sys.stderr)
    with open_mart(name, root) as db:
        query(db, sql)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--version", default="v1", help="Study query list version")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", type=Path, help="Study SQL file")
    mode.add_argument("--check", action="store_true", help="Check all registered SQL locally")
    mode.add_argument("--reference", choices=SOURCES, help="Use a full native warehouse for review")
    args = parser.parse_args()
    if args.run:
        run(args.root, args.run, args.version)
    elif args.reference:
        print(json.dumps(reference(args.reference, args.root, args.version), indent=2))
    else:
        check(args.root, args.version)
