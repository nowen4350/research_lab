"""Rank the local arXiv catalog by recorded citations to preprints, preserving ties."""

import argparse
import io
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from arxiv_catalog import check as check_catalog
from arxiv_source import PIN
from botocore.exceptions import BotoCoreError, ClientError
from text_archive import DEFAULT, HERE, INDEX, checked_locator, hashes
from text_source import fetch
from text_store import preflight, put, verify_head

ROOT = DEFAULT.parent
COUNTS = "crossref-2026-07.parquet"
DATABASE = "reading.duckdb"
REV = "417e40a7e2d4e0ea1517769a0c27ca97a65d794f"
BACKUP = f"keep/arxiv/citations/v1/{REV[:12]}/"
LOGICAL_HASH = "f4b6915303c33be313d6e6e24f372783f775fa3131168c163e30a7448e311812"
CONFIG = {"threads": 2, "memory_limit": "2GiB", "temp_directory": ""}


class Source:
    name = "data/all.parquet"
    url = (
        f"https://huggingface.co/datasets/cometadata/crossref-arxiv-citations/resolve/{REV}/{name}"
    )
    size = 333_514_663
    sha256 = "122a4adfc5db54e8d021e6a9ff716735ec659ff8c51d74f391adbd97573206ca"


def check_counts(file):
    """Check the values independently of Parquet encoding or row order."""
    with duckdb.connect(config=CONFIG) as db:
        db.read_parquet(str(file)).create_view("counts")
        result = db.sql("""
           SELECT count(*), count(distinct arxiv_id), sum(citation_count), sum(reference_count),
                  sha256(string_agg(arxiv_id||'|'||citation_count||'|'||reference_count,
                                    chr(10) order by arxiv_id))
           FROM counts
        """).fetchall()
    if result != [(1_042_011, 1_042_011, 5_999_691, 6_028_756, LOGICAL_HASH)]:
        raise ValueError("Citation counts differ from the pinned snapshot")


def prepare(folder, download=fetch):
    """Keep only three CC0 columns. No raw reference lists are stored."""
    dest = folder / COUNTS
    if not dest.exists():
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with TemporaryDirectory(dir=folder) as tmp:
            file = Path(tmp) / COUNTS
            with download(Source) as raw:
                table = pq.ParquetFile(pa.BufferReader(raw.getbuffer())).read(
                    columns=["arxiv_id", "citation_count", "reference_count"], use_threads=False
                )
            pq.write_table(table, file, compression="zstd")
            check_counts(file)
            dest.hardlink_to(file)
    else:
        check_counts(dest)
    return dest


def backup(store, file):
    check_counts(file)
    preflight(store, BACKUP)
    data = file.read_bytes()
    h = hashes(data)
    put(store, COUNTS, io.BytesIO(data), h["sha256"], h["md5"], prefix=BACKUP, revision=REV)


def recover(store, folder):
    """Verify the canonical data before exposing restored counts to a query."""
    dest = folder / COUNTS
    if dest.exists():
        check_counts(dest)
        return dest
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    key = BACKUP + COUNTS
    reply = store.client.get_object(Bucket=store.bucket, Key=key)
    with reply["Body"] as f:
        data = f.read(16 * 1024**2)
    h = hashes(data)
    verify_head(reply, h["bytes"], h["sha256"], h["md5"], revision=REV)
    with TemporaryDirectory(dir=folder) as tmp:
        temp = Path(tmp) / COUNTS
        temp.write_bytes(data)
        check_counts(temp)
        dest.hardlink_to(temp)
    return dest


def create_views(db, files, counts, locator):
    """Store counts and stable ranks. Article metadata and text locations remain views."""
    db.read_parquet(files).create_view("catalog")
    db.read_parquet(str(locator)).create_view("locations")
    db.read_parquet(str(counts)).create_view("all_counts")
    db.execute("""
        CREATE TABLE cited AS
        SELECT arxiv_id,citation_count,reference_count,
               rank() OVER (ORDER BY citation_count DESC) AS citation_rank,
               count(*) OVER (PARTITION BY citation_count) AS tied,
               row_number() OVER (
                   ORDER BY citation_count DESC,sha256(arxiv_id),arxiv_id
               ) AS list_position
        FROM all_counts SEMI JOIN catalog USING (arxiv_id)
        ORDER BY list_position;
        CREATE VIEW papers AS
        SELECT a.*, c.citation_count,c.reference_count,c.citation_rank,c.tied,c.list_position,
               l.arxiv_id IS NOT NULL AS in_markdown,coalesce(l.text_bytes,0)>0 AS has_text,
               l.word_count,l.text_bytes,l.part,l.row_group,l.row_index
        FROM catalog a LEFT JOIN cited c USING (arxiv_id)
        LEFT JOIN locations l USING (arxiv_id);
        CREATE VIEW top_million AS SELECT * FROM papers WHERE list_position<=1000000;
        CREATE VIEW readable AS SELECT * FROM papers WHERE has_text;
    """)


def describe(db, limit=1_000_000):
    info = db.execute(
        """
        SELECT count(*) AS catalog,
            count(citation_count) AS indexed_citations,
            countif(in_markdown) AS in_markdown,
            countif(has_text) AS readable,
            countif(has_text AND citation_count IS NOT NULL) AS readable_with_counts,
            countif(citation_count >= 10) AS at_least_ten,
            countif(has_text AND citation_count >= 10) AS readable_at_least_ten,
            countif(citation_count >= 100) AS at_least_hundred,
            countif(has_text AND citation_count >= 100) AS readable_at_least_hundred,
            countif(citation_count >= 1000) AS at_least_thousand,
            countif(has_text AND citation_count >= 1000) AS readable_at_least_thousand,
            countif(citation_count > 1) AS above_one,
            countif(has_text AND citation_count > 1) AS readable_above_one,
            countif(citation_count = 1) AS one_citation,
            countif(has_text AND citation_count = 1) AS readable_one_citation,
            countif(list_position <= $1) AS selected,
            countif(has_text AND list_position <= $1) AS selected_readable,
            max(citation_count) FILTER (list_position = $1) AS cutoff,
            max(tied) FILTER (list_position = $1) AS tied_at_cutoff
        FROM papers
    """,
        [limit],
    )
    report = dict(zip((c[0] for c in info.description), info.fetchall()[0], strict=True))
    if report["cutoff"] == 1:
        # The exact overlap at the cutoff depends on the arbitrary tie-break.
        places = report["selected"] - report["above_one"]
        missing = report["one_citation"] - report["readable_one_citation"]
        report["min_selected_readable"] = report["readable_above_one"] + max(0, places - missing)
        report["max_selected_readable"] = report["readable_above_one"] + min(
            places, report["readable_one_citation"]
        )
    return report


def build(root, counts):
    root = root.resolve()
    folder = root / f"catalog-{PIN.version}"
    catalog = check_catalog(folder)
    text = root / DEFAULT.name
    local = checked_locator(text)
    files = sorted(folder.glob("*.parquet"))
    dest = root / DATABASE
    if dest.exists():
        raise FileExistsError("Choose a new root when building a fresh reading database")
    with TemporaryDirectory(dir=root) as tmp:
        dbfile = Path(tmp) / DATABASE
        with duckdb.connect(str(dbfile), config=CONFIG) as db:
            create_views(db, list(map(str, files)), counts.resolve(), text / INDEX)
        with duckdb.connect(str(dbfile), read_only=True, config=CONFIG) as db:
            report = describe(db)
            if (
                report["catalog"] != catalog["summary"]["papers"]
                or report["indexed_citations"] != 1_042_010
                or report["selected"] != 1_000_000
                or report["in_markdown"] != local["summary"]["distinct_ids"]
            ):
                raise ValueError("Unexpected coverage or duplicate paper IDs")
        dest.hardlink_to(dbfile)
    return report


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--counts-only", action="store_true")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true")
    action.add_argument(
        "--backup-counts", action="store_true", help="keep verified counts in private R2"
    )
    action.add_argument(
        "--restore-counts", action="store_true", help="recover the small count table from R2"
    )
    args = parser.parse_args()
    root = args.root.resolve()
    if args.backup_counts or args.restore_counts:
        sys.path.insert(0, str(HERE.parent / "pubmed"))
        from warehouse.storage import R2, safe_error

        try:
            if args.backup_counts:
                backup(R2(), root / COUNTS)
                print("Verified", BACKUP + COUNTS)
            else:
                print("Verified", recover(R2(), root))
        except (BotoCoreError, ClientError) as exc:
            parser.error(safe_error(exc))
        return
    if args.check:
        check_counts(root / COUNTS)
        if args.counts_only:
            print("Verified", root / COUNTS)
            return
        checked_locator(root / DEFAULT.name)
        check_catalog(root / f"catalog-{PIN.version}")
        with duckdb.connect(str(root / DATABASE), read_only=True, config=CONFIG) as db:
            result = describe(db)
        if result != json.loads(Path(__file__).with_name("ranking-316.json").read_bytes()):
            raise ValueError("Coverage differs from the reference run")
    else:
        counts = prepare(root)
        if args.counts_only:
            print("Verified", counts)
            return
        result = build(root, counts)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
