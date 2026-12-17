"""Count possible publication matches without pooling any of the studies."""

import argparse
import json
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
SQL = (HERE / "bridge.sql").read_text()


def summarize(db):
    db.execute(SQL)
    results = db.execute("""
        SELECT (SELECT count(*) FROM preprints) AS arxiv,
               (SELECT count(*) FROM articles) AS pubmed,
               (SELECT count(*) FROM arxiv_dois) AS usable_arxiv_rows,
               count(*) AS shared_dois,
               count(*) FILTER (WHERE arxiv_n=1 AND pubmed_n=1) AS one_to_one,
               count(*) FILTER (WHERE arxiv_n>1) AS multiple_preprints,
               count(*) FILTER (WHERE pubmed_n>1) AS multiple_pubmed,
               sum(arxiv_n) AS matching_preprints, sum(pubmed_n) AS matching_pubmed,
               sum(arxiv_n * pubmed_n) AS candidate_pairs
        FROM shared
    """)
    data = dict(zip((c[0] for c in results.description), results.fetchall()[0], strict=True))
    if not data["shared_dois"]:
        raise ValueError("No shared DOIs in this comparison")
    data["pubmed_snapshot"] = db.execute("SELECT id FROM snapshot").fetchall()[0][0]
    return data


def pairs(db, result, out):
    """Keep many-to-many matches and the identifying versions on every row."""
    table = db.sql(
        """
        SELECT 'arxiv:' || arxiv_id AS preprint, 'pmid:' || pmid AS article, doi,
               arxiv_n, pubmed_n, ? AS arxiv_version, ? AS pubmed_snapshot
        FROM candidates ORDER BY doi, arxiv_id, pmid
    """,
        params=[result["arxiv_version"], result["pubmed_snapshot"]],
    ).to_arrow_table()
    if table.num_rows != result["candidate_pairs"]:
        raise ValueError("Pair count changed")
    pq.write_table(table, out, compression="zstd")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--pairs", type=Path, help="save candidate links privately as Parquet")
    args = parser.parse_args()
    config = {"threads": 2, "temp_directory": "", "memory_limit": "4GiB"}
    manifest = json.loads((args.catalog / "manifest.json").read_bytes())
    files = [str(p.resolve()) for p in sorted(args.catalog.glob("*.parquet"))]
    if {Path(p).name: Path(p).stat().st_size for p in files} != {
        name: obj["bytes"] for name, obj in manifest["parts"].items()
    }:
        raise ValueError("Catalog files differ from manifest")
    with duckdb.connect(str(args.database), read_only=True, config=config) as db:
        db.execute("SET allowed_paths=?", [files])
        db.execute("SET enable_external_access=false")
        db.register("preprints", db.read_parquet(files))
        result = summarize(db)
        result["arxiv_version"] = manifest["version"]
        if result["arxiv"] != manifest["summary"]["papers"]:
            raise ValueError("Paper count differs from manifest")
        if args.check and result != json.loads((HERE / "bridge-316.json").read_bytes()):
            raise ValueError("Counts differ from reference")
        if args.pairs:
            with args.pairs.open("xb") as out:
                pairs(db, result, out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
