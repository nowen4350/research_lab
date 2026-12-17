"""Make an offline cholangiocarcinoma database and aggregate method counts."""

import argparse
import hashlib
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from .native import path
from .snapshot import connect, sql_string

RECIPE = Path(__file__).with_name("literature.sql")
TOPIC = "cholangiocarcinoma"


def build(root: Path) -> Path:
    source = path(root, "full")
    target = path(root, TOPIC)
    if not source.is_file():
        raise ValueError(f"Missing native source {source}")
    if target.exists():
        raise FileExistsError(f"Preserving existing {target}")
    recipe = RECIPE.read_bytes()
    with TemporaryDirectory(dir=source.parent) as folder:
        output = Path(folder) / target.name
        with connect(None, output) as db:
            db.execute(f"ATTACH {sql_string(source)} AS src (READ_ONLY)")
            db.execute("SET enable_external_access=false")
            db.execute(recipe.decode())
            db.execute("ALTER TABLE snapshot ADD COLUMN recipe_sha256 VARCHAR")
            db.execute(
                "UPDATE snapshot SET recipe_sha256 = ?", [hashlib.sha256(recipe).hexdigest()]
            )
            topics, unique, matched = db.sql("""
                SELECT count(*), count(DISTINCT pmid), countif(scope = 'direct') FROM articles
            """).fetchall()[0]
            rows, seen = db.sql("""
                SELECT sum(papers), sum(papers) FILTER (WHERE screened) FROM methods
            """).fetchall()[0]
            if not matched or topics != unique or not rows or not seen:
                raise ValueError("Empty or inconsistent literature slice")
            expected = db.sql("SELECT count(*) FROM src.studies").fetchall()[0][0]
            if seen != expected:
                raise ValueError("Incomplete study screen")
            print(f"{topics:,} topic records, {rows:,} abstracts, {seen:,} screened", flush=True)
        output.chmod(0o600)
        target.hardlink_to(output)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    start = time.monotonic()
    dest = build(parser.parse_args().root.resolve())
    print(dest, dest.stat().st_size, "bytes", round(time.monotonic() - start, 2), "seconds")
