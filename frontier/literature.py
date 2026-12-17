"""Join small SQLite citation records to a read-only DuckDB literature search."""

import gzip
import json
from contextlib import contextmanager
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa

LOCAL = Path(__file__).resolve().parents[1] / ".local"
ARXIV = LOCAL / "arxiv/catalog-316"
PUBMED = LOCAL / "pubmed-screen.duckdb"
CONFIG = {
    "enable_external_access": False,
    "threads": 2,
    "memory_limit": "2GiB",
    "temp_directory": "",
}


def index_screen(cache, path):
    """Project the existing four-topic extract into a small native file once."""
    if path.exists():
        raise FileExistsError("Choose a fresh output for a new snapshot")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as scratch:
        temp = Path(scratch) / "screen.duckdb"
        with gzip.open(cache, "rt") as src, duckdb.connect(str(temp), config=CONFIG) as db:
            header = json.loads(src.readline())
            db.execute(
                "CREATE TABLE snapshot AS SELECT ? AS id, 'four title screens' AS scope",
                [header["snapshot"]],
            )
            db.execute("""CREATE TABLE articles (pmid BIGINT PRIMARY KEY, year INTEGER,
                       title VARCHAR, abstract VARCHAR, doi VARCHAR,
                       publication_types VARCHAR[])""")
            for batch in batched(src, 2048):
                records = []
                for raw in batch:
                    i, year, *flags, title, abstract, doi, types, _ = json.loads(raw)
                    if len(flags) != 4 or not any(flags):
                        raise ValueError("Expected the four-topic PubMed extract")
                    records.append(
                        {
                            "pmid": i,
                            "year": year,
                            "title": title,
                            "abstract": abstract,
                            "doi": doi,
                            "publication_types": types or [],
                        }
                    )
                db.register("batch_data", pa.Table.from_pylist(records))
                db.execute("INSERT INTO articles BY NAME SELECT * FROM batch_data")
                db.unregister("batch_data")
            n = db.execute("SELECT count(*) FROM articles").fetchone()[0]
            if not n:
                raise ValueError("Empty PubMed title screen")
        temp.rename(path)
    return {"papers": n, "snapshot": header["snapshot"], "file": str(path)}


@contextmanager
def corpus(source, location):
    if source == "pubmed":
        path = location or PUBMED
        if not path.is_file():
            raise ValueError("Supply a native PubMed file with --path or run index-screen first")
        with duckdb.connect(str(path), read_only=True, config=CONFIG) as db:
            info = db.execute("SELECT id FROM snapshot").fetchone()
            if not info:
                raise ValueError("Missing PubMed snapshot")
            snapshot = info[0]
            if "scope" in db.table("snapshot").columns:
                snapshot += " / " + db.execute("SELECT scope FROM snapshot").fetchone()[0]
            db.execute("""
                CREATE TEMP VIEW library AS
                SELECT 'pmid:' || pmid AS ref, year, title, abstract, doi
                FROM articles WHERE NOT coalesce(list_has_any(publication_types,
                  ['Retracted Publication','Retraction of Publication','Expression of Concern',
                   'Published Erratum']), false)
            """)
            yield db, snapshot
    elif source == "arxiv":
        folder = (location or ARXIV).resolve()
        manifest = json.loads((folder / "manifest.json").read_bytes())
        files = []
        for name, obj in manifest["parts"].items():
            path = (folder / name).resolve()
            if (
                path.parent != folder
                or path.suffix != ".parquet"
                or path.stat().st_size != obj["bytes"]
            ):
                raise ValueError("Unexpected catalog file or size")
            files.append(str(path))
        if not files or manifest["layout"] != 1:
            raise ValueError("Unsupported or empty arXiv catalog")
        with duckdb.connect(config={**CONFIG, "enable_external_access": True}) as db:
            db.execute("SET allowed_paths=?", [files])
            db.execute("SET enable_external_access=false")
            db.read_parquet(files).create_view("catalog")
            db.execute("""
                CREATE VIEW library AS SELECT 'arxiv:' || arxiv_id AS ref,
                year(submitted) AS year, title, abstract, doi FROM catalog
            """)
            yield db, f"arXiv / Cornell {manifest['version']}"
    else:
        raise ValueError(f"Unknown catalog {source}")


def search(notebook, source, terms, *, path=None, titles=False, unseen=False, limit=10):
    """Match literal phrases. Notes annotate hits and never change the text score."""
    if not terms or any(not t.strip() for t in terms) or limit < 1:
        raise ValueError("Use one or more nonempty phrases and a positive result limit")
    terms = list(dict.fromkeys(t.strip().lower() for t in terms))
    refs = notebook.execute(
        "SELECT DISTINCT ref,question_id FROM notes WHERE ref IS NOT NULL"
    ).fetchall()
    mentions = pa.table(
        {
            "ref": pa.array([r[0] for r in refs], type=pa.string()),
            "question_id": pa.array([r[1] for r in refs], type=pa.string()),
        }
    )
    title = "contains(lower(title), ?)"
    term = title if titles else f"({title} OR contains(lower(abstract), ?))"
    condition = " AND ".join(term for _ in terms)
    score = " + ".join(f"CAST({title} AS INT)" for _ in terms)
    parameters = terms + [t for t in terms for _ in range(1 if titles else 2)] + [limit]
    exclude = "AND ref NOT IN (SELECT ref FROM mentions)" if unseen else ""
    with corpus(source, path) as (db, snapshot):
        db.register("mentions", mentions)
        result = db.execute(
            f"""
            WITH hits AS (
                SELECT ref, year, title, doi, {score} AS title_hits FROM library
                WHERE {condition} {exclude}
                ORDER BY title_hits DESC, year DESC, ref LIMIT ?
            ), known AS (
                SELECT ref, list(question_id ORDER BY question_id) AS questions
                FROM mentions GROUP BY ref
            )
            SELECT hits.*, coalesce(known.questions, []) AS mentioned_in
            FROM hits LEFT JOIN known USING(ref)
            ORDER BY title_hits DESC, year DESC, ref
        """,
            parameters,
        )
        names = [col[0] for col in result.description]
        hits = [dict(zip(names, row, strict=True)) for row in result.fetchall()]
    return {
        "snapshot": snapshot,
        "terms": terms,
        "titles_only": titles,
        "unseen_only": unseen,
        "limit": limit,
        "hits": hits,
    }


def matches(ref, path=None):
    """A shared DOI is a reason to compare records. Preserve all candidates."""
    path = (path or LOCAL / "publication-links.parquet").resolve()
    if not path.is_file():
        raise ValueError("Run data/arxiv/bridge.py with --pairs first")
    key = ref.removeprefix("doi:").strip().lower()
    with duckdb.connect(config={**CONFIG, "enable_external_access": True}) as db:
        db.execute("SET allowed_paths=?", [[str(path)]])
        db.execute("SET enable_external_access=false")
        result = db.execute(
            """
            SELECT * FROM read_parquet(?) WHERE preprint=? OR article=? OR doi=?
            ORDER BY doi, preprint, article
        """,
            [str(path), key, key, key],
        )
        rows = [
            dict(zip((c[0] for c in result.description), r, strict=True)) for r in result.fetchall()
        ]
        return {"reference": ref, "candidate_links": rows}
