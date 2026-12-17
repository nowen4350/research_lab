"""Turn a Cornell metadata ZIP into local, column-selective DuckDB inputs."""

import argparse
import io
import json
import tempfile
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from zipfile import ZipFile

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from arxiv_source import MEMBER, PIN, digest, verify

LAYOUT = 1
GROUPS = {"math", "cs", "stat", "q-bio", "q-fin", "econ", "eess", "physics"}
SCHEMA = pa.schema(
    [
        ("arxiv_id", pa.string()),
        ("submitted", pa.date32()),
        ("updated", pa.date32()),
        ("version", pa.string()),
        ("primary_category", pa.string()),
        ("categories", pa.list_(pa.string())),
        ("title", pa.string()),
        ("abstract", pa.string()),
        ("authors", pa.string()),
        ("doi", pa.string()),
        ("journal_ref", pa.string()),
        ("license", pa.string()),
    ]
)


def clean(value):
    return " ".join(value.split()) if value else None


def record(data):
    versions = data["versions"]
    labels = data["categories"].split()
    if not data["id"] or not versions or not labels or not clean(data["title"]):
        raise ValueError("Expected an identifier, version history, category and title")
    return {
        "arxiv_id": data["id"],
        "submitted": parsedate_to_datetime(versions[0]["created"]).date(),
        "updated": date.fromisoformat(data["update_date"]),
        "version": versions[-1]["version"],
        "primary_category": labels[0],
        "categories": labels,
        "title": clean(data["title"]),
        "abstract": clean(data["abstract"]),
        "authors": clean(data["authors"]),
        "doi": clean(data["doi"]),
        "journal_ref": clean(data["journal-ref"]),
        "license": data["license"],
    }


def shard(label):
    area = label.split(".", 1)[0]
    return area if area in GROUPS else "other"


def convert(archive, target, batch_size=12_288):
    """Read the ZIP member once, never materializing the uncompressed JSON file."""
    batches = defaultdict(list)
    writers = {}
    totals = Counter()
    with ZipFile(archive) as z, z.open(MEMBER) as src, ExitStack() as files:

        def flush(area, rows):
            if area not in writers:
                writer = pq.ParquetWriter(
                    target / f"{area}.parquet",
                    SCHEMA,
                    compression="zstd",
                    compression_level=5,
                    use_dictionary=["primary_category", "version", "license"],
                    write_statistics=["arxiv_id", "submitted", "updated", "primary_category"],
                )
                writers[area] = files.enter_context(writer)
            writers[area].write_table(pa.Table.from_pylist(rows, schema=SCHEMA))
            totals[area] += len(rows)
            rows.clear()

        for number, raw in enumerate(io.BufferedReader(src, 1024 * 1024), 1):
            try:
                row = record(json.loads(raw))
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                raise ValueError(f"Invalid metadata at row {number}") from exc
            area = shard(row["primary_category"])
            batch = batches[area]
            batch.append(row)
            if len(batch) >= batch_size:
                flush(area, batch)
            if number % 500_000 == 0:
                print(f"Read {number:,} records", flush=True)
        for area, rows in batches.items():
            if rows:
                flush(area, rows)
    if not totals:
        raise ValueError("No metadata records")
    return dict(totals)


def inspect(folder, counts):
    """Independently count every record, checking identity across all the files."""
    files = sorted(folder.glob("*.parquet"))
    if not counts or {p.stem for p in files} != counts.keys():
        raise ValueError("The expected Parquet files are missing or changed")
    for path in files:
        if pq.ParquetFile(path).metadata.num_rows != counts[path.stem]:
            raise ValueError("File row count mismatch")
    config = {"threads": 2, "memory_limit": "2GiB", "temp_directory": ""}
    with duckdb.connect(config=config) as db:
        db.read_parquet([str(f) for f in files]).create_view("papers")
        n, identifiers, titles, abstracts, dois, first, last = db.execute("""
            SELECT count(*), count(DISTINCT arxiv_id), count(title), count(abstract),
                   count(doi), min(submitted), max(submitted)
            FROM papers
        """).fetchone()
    if not n or n != sum(counts.values()) or identifiers != n or titles != n:
        raise ValueError("Unexpected number of unique papers or titles")
    return {
        "papers": n,
        "abstracts": abstracts,
        "dois": dois,
        "first_submission": first.isoformat(),
        "last_submission": last.isoformat(),
    }


def fingerprint(path):
    return {"bytes": path.stat().st_size, "sha256": digest(path)}


def build(archive, destination, release=PIN):
    if destination.exists():
        raise FileExistsError("Use a new destination for a new conversion")
    verify(archive, release)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        output = Path(scratch) / "catalog"
        output.mkdir()
        counts = convert(archive, output)
        manifest = {
            "layout": LAYOUT,
            "version": release.version,
            "source": release.url,
            "archive": fingerprint(archive),
            "parts": {p.name: fingerprint(p) for p in sorted(output.glob("*.parquet"))},
            "rows": counts,
            "summary": inspect(output, counts),
        }
        (output / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
        output.rename(destination)
    return manifest


def check(folder, release=PIN):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if manifest["layout"] != LAYOUT or manifest["version"] != release.version:
        raise ValueError("Unexpected catalog version")
    parts = {p.name: fingerprint(p) for p in sorted(folder.glob("*.parquet"))}
    if parts != manifest["parts"] or inspect(folder, manifest["rows"]) != manifest["summary"]:
        raise ValueError("Catalog differs from its manifest")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    archive = args.folder / f"arxiv-{PIN.version}.zip"
    destination = args.folder / f"catalog-{PIN.version}"
    result = check(destination) if args.check else build(archive, destination)
    print(json.dumps(result["summary"], indent=2))
