"""Search literal phrases in a private local mirror. No cloud or extension access."""

import argparse
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow.parquet as pq
from text_archive import DEFAULT, INDEX, checked_locator
from text_mirror import plan
from text_source import REVISION

DATABASE = "fulltext.duckdb"
CONFIG = {"memory_limit": "4GiB", "threads": 4, "temp_directory": ""}


def select(folder, manifest, division=None, year=None):
    parts = {
        name: item
        for name, item in manifest["parts"].items()
        if (division is None or name.split("/")[0] == division)
        and (year is None or name.split("/")[1] == str(year))
    }
    files = plan(folder, parts)
    if any(not path.is_file() for path in files.values()):
        raise ValueError("Incomplete selection. Download the missing files before searching.")
    return [str(files[k].resolve()) for k in sorted(files)], {
        "files": len(parts),
        "papers": sum(part["rows"] for part in parts.values()),
        "compressed_bytes": sum(part["bytes"] for part in parts.values()),
    }


@contextmanager
def library(files, locator, path=":memory:", counts=None):
    """Restrict DuckDB to the selected local files, with disk spill disabled."""
    with duckdb.connect(str(path), config=CONFIG) as db:
        allowed = [*files, str(locator)]
        if counts is not None:
            allowed.append(str(counts))
        db.execute("SET allowed_paths=?", [allowed])
        db.execute("SET enable_external_access=false")
        db.read_parquet(files).create_view("papers")
        db.read_parquet(str(locator)).create_view("locations")
        if counts is not None:
            db.read_parquet(str(counts)).create_view("citations")
        yield db


def build(folder):
    """Persist views over a complete release, never materialize the paper bodies."""
    folder = folder.resolve()
    manifest = checked_locator(folder)
    files, scope = select(folder, manifest)
    target = folder / DATABASE
    if target.exists():
        raise FileExistsError("A local DuckDB file already exists")
    with TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / DATABASE
        with library(files, folder / INDEX, path) as db:
            counts = db.execute("""
                SELECT count(*), count(DISTINCT p.arxiv_id), count(l.arxiv_id),
                       countif(p.word_count IS DISTINCT FROM l.word_count)
                FROM papers p LEFT JOIN locations l USING (arxiv_id)
            """).fetchone()
            if counts != (scope["papers"], scope["papers"], scope["papers"], 0):
                raise ValueError("Local paper IDs or lengths differ from the locator")
            db.execute(
                "CREATE TABLE snapshot AS SELECT ? AS revision, ? AS papers",
                [REVISION, scope["papers"]],
            )
        target.hardlink_to(path)
    return {"database": str(target), **scope}


def load_hits(path, key):
    with pq.ParquetFile(path, page_checksum_verification=True) as file:
        meta = file.schema_arrow.metadata or {}
        if meta.get(b"selection") != key.encode() or file.schema_arrow.names != ["arxiv_id"]:
            raise ValueError("Cached matches belong to a different selection")
        return file.read(use_threads=False)


def matches(db, folder, terms, division, year, cache):
    # Preserve the literal input. A new revision, matcher or partition has a different key.
    query = ["literal-il-v1", REVISION, duckdb.__version__, terms, division, year]
    key = hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest()
    path = folder / "matches" / f"{key}.parquet"
    if cache and path.is_file():
        return load_hits(path, key), True, path
    predicate = " AND ".join("regexp_matches(text, ?, 'il')" for _ in terms)
    hits = db.sql(
        f"SELECT arxiv_id FROM papers WHERE {predicate} ORDER BY arxiv_id", params=terms
    ).to_arrow_table()
    if not cache:
        return hits, False, None
    hits = hits.replace_schema_metadata({"selection": key, "revision": REVISION})
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        staging = Path(tmp) / "hits"
        pq.write_table(hits, staging, compression="zstd", write_page_checksum=True)
        try:
            path.hardlink_to(staging)
        except FileExistsError:
            if not hits.equals(load_hits(path, key)):
                raise ValueError("Conflicting results from a concurrent scan") from None
    return hits, False, path


def examples(db, folder, hits, limit, cited):
    """Pick IDs in the small locator first. Only open title columns in the selected files."""
    db.register("matches", hits)
    if cited:
        source = "locations JOIN citations USING(arxiv_id)"
        extra = ", citation_count"
        order = "citation_count DESC, sha256(arxiv_id), arxiv_id"
    else:
        source = "locations"
        extra = ""
        order = "split_part(part, '/', 2) DESC, arxiv_id"
    picked = db.sql(
        f"""
        SELECT arxiv_id, part {extra} FROM {source} SEMI JOIN matches USING (arxiv_id)
        ORDER BY {order} LIMIT ?
    """,
        params=[limit],
    ).to_arrow_table()
    files = sorted({str(folder / "papers" / p) for p in picked["part"].to_pylist()})
    if not cited and len(picked) != min(len(hits), limit):
        raise ValueError("Unknown paper in the matching IDs")
    if not files:
        return []
    db.register("picked", picked)
    db.read_parquet(files).create_view("examples")
    result = (
        db.sql(f"""
        SELECT arxiv_id, year, title {extra} FROM examples JOIN picked USING (arxiv_id)
        ORDER BY {order}
    """)
        .to_arrow_table()
        .to_pylist()
    )
    if len(result) != len(picked):
        raise ValueError("Selected paper missing from local files")
    return result


def search(folder, terms, *, division=None, year=None, limit=10, cache=True, cited=False):
    if not terms or any(not t.strip() for t in terms) or limit < 0:
        raise ValueError("Use nonempty literal phrases and a nonnegative result limit")
    terms = sorted({t.strip().lower() if t.isascii() else t.strip() for t in terms})
    folder = folder.resolve()
    files, scope = select(folder, checked_locator(folder), division, year)
    counts = None
    if cited:
        from ranking import COUNTS, check_counts

        counts = folder.parent / COUNTS
        check_counts(counts)
    shown = []
    with library(files, folder / INDEX, counts=counts) as db:
        hits, reused, path = matches(db, folder, terms, division, year, cache)
        if len(hits) > scope["papers"] or hits["arxiv_id"].null_count:
            raise ValueError("Unexpected matches for the selected files")
        if limit and len(hits):
            shown = examples(db, folder, hits, limit, cited)
    return {
        "revision": REVISION,
        "scope": scope,
        "division": division,
        "year": year,
        "terms": terms,
        "count": len(hits),
        "example_order": "Crossref 2026-07 matches only" if cited else "newest first",
        "cache_hit": reused,
        "ids": str(path) if path else None,
        "hits": shown,
    }


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEFAULT)
    parser.add_argument(
        "--build", action="store_true", help="create a small view-only DuckDB catalog"
    )
    parser.add_argument("terms", nargs="*", help="require every phrase in the extracted Markdown")
    parser.add_argument("--division", help="primary archive, for example cs or q-bio")
    parser.add_argument("--year", type=int, help="first submission year")
    parser.add_argument(
        "--cited", action="store_true", help="show examples ranked by recorded preprint citations"
    )
    parser.add_argument("--limit", type=int, default=10, help="examples to show, 0 for count only")
    parser.add_argument(
        "--no-cache", action="store_true", help="scan without reading or saving hits"
    )
    args = parser.parse_args()
    if args.build and (
        args.terms or args.division is not None or args.year is not None or args.cited
    ):
        parser.error("--build applies to the whole archive. Run a search separately.")
    try:
        info = (
            build(args.folder)
            if args.build
            else search(
                args.folder,
                args.terms,
                division=args.division,
                year=args.year,
                limit=args.limit,
                cache=not args.no_cache,
                cited=args.cited,
            )
        )
    except (OSError, ValueError, duckdb.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
