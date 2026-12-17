"""Federate local indexes and the optional offline Markdown mirror. No network fallback."""

import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import duckdb

from .catalog import Catalog, card
from .index import CONFIG, warehouse
from .query import SOURCES, Query, identify, terms

DEFAULT = Path(__file__).resolve().parents[1] / ".local" / "papers.json"


class Unavailable(RuntimeError):
    """A configured local dataset or worker could not complete an operation."""


def execute(command, *, args=(), payload=None, timeout=120):
    if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
        raise ValueError("Configure a fixed local command as a list of arguments")
    try:
        raw = subprocess.run(
            [*command, *args],
            input=json.dumps(payload).encode() if payload else b"",
            capture_output=True,
            check=True,
            timeout=timeout,
        )
        return json.loads(raw.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        raise Unavailable(
            "Local worker unavailable. Check the mirror and worker configuration"
        ) from exc


class Library:
    def __init__(self, config):
        self.config = config
        self.collections = [s for s in SOURCES if s in config]
        if not self.collections:
            raise ValueError("Configure a PubMed or arXiv index")
        self.mirror = config.get("texts", {})

    @classmethod
    def load(cls, path=DEFAULT):
        if not path.is_file():
            raise ValueError("No local configuration. See papers/README.md to build an index")
        return cls(json.loads(path.read_bytes()))

    def run(self, source, op, **kwargs):
        if source not in self.collections:
            raise ValueError(f"No {source} index configured. Choose an installed collection")
        item = self.config[source]
        task = {"op": op, **kwargs}
        if "command" in item:
            packet = execute(item["command"], payload=task)
            if "error" in packet:
                raise ValueError(packet["error"])
            return packet["response"]
        return Catalog(source, item["index"], item["database"]).run(task)

    def info(self):
        return {
            "collections": {s: self.run(s, "info") for s in self.collections},
            "bodies": "arxiv" in self.collections and bool(self.mirror),
        }

    def search(self, query):
        if query.scope == "body":
            return query.combine({"arxiv": self.body_search(query)})
        with ThreadPoolExecutor(max_workers=len(query.collections)) as pool:
            pending = {
                source: pool.submit(self.run, source, "search", query=asdict(query))
                for source in query.collections
            }
            return query.combine({source: future.result() for source, future in pending.items()})

    def links(self, source, ref):
        if "links" not in self.config or len(self.collections) < 2:
            return []
        name, other = ("article", "preprint") if source == "pubmed" else ("preprint", "article")
        path = Path(self.config["links"]).resolve()
        with duckdb.connect(config=CONFIG) as db:
            db.execute("SET allowed_paths=?", [[str(path)]])
            db.execute("SET enable_external_access=false")
            rows = db.execute(
                f"SELECT {other}, doi FROM read_parquet(?) WHERE {name}=? ORDER BY 1",
                [str(path), ref],
            ).fetchall()
        return [{"ref": k, "doi": doi} for k, doi in rows]

    def show(self, ref):
        source, _ = identify(ref)
        result = self.run(source, "show", ref=ref)
        result["same_doi"] = self.links(source, result["ref"])
        return result

    def cards(self, refs):
        if not isinstance(refs, list) or not 1 <= len(refs) <= 500:
            raise ValueError("Enter up to 500 paper IDs from one collection")
        source = identify(refs[0])[0]
        if any(identify(ref)[0] != source for ref in refs):
            raise ValueError("Choose references from one collection")
        return self.run(source, "cards", refs=refs)

    def overlap(self, refs):
        return self.run("pubmed", "overlap", refs=refs)

    def request(self, message):
        if not isinstance(message, dict):
            raise ValueError("Expected a JSON object")
        op = message.get("op")
        if op == "search":
            try:
                return self.search(Query(**message["query"]))
            except (TypeError, KeyError) as exc:
                raise ValueError("Invalid search fields") from exc
        if op == "info":
            return self.info()
        if op == "show":
            return self.show(message.get("ref"))
        if op == "cards":
            return self.cards(message.get("refs"))
        if op == "overlap":
            return self.overlap(message.get("refs"))
        if op == "passage":
            return self.passage(
                message.get("ref"), message.get("phrase", ""), message.get("start", 0)
            )
        raise ValueError("Unknown local search operation")

    def text_folder(self):
        if not self.mirror or "arxiv" not in self.collections:
            raise ValueError("No local arXiv Markdown mirror configured")
        return Path(self.mirror["folder"]).resolve()

    def body_search(self, query):
        root = self.text_folder()
        if "database" not in self.config["arxiv"]:
            raise ValueError("Body search requires a local arXiv reading database")
        catalog = self.run("arxiv", "info")
        phrases = terms(query.q, body=True)
        report = execute(self.mirror["search"], args=["--limit", "0", "--", *phrases], timeout=1200)
        if report["scope"]["papers"] != catalog["counts"]["bodies"]:
            raise Unavailable("Markdown coverage differs from the installed reading index")
        path = Path(report["ids"]).resolve()
        if (
            path.parent != root / "matches"
            or not re.fullmatch("[a-f0-9]{64}[.]parquet", path.name)
            or sorted({s.lower() if s.isascii() else s for s in phrases}) != report["terms"]
        ):
            raise Unavailable("Unexpected match file from the local mirror")
        import pyarrow.parquet as pq

        with pq.ParquetFile(path, page_checksum_verification=True) as source:
            meta = source.schema_arrow.metadata or {}
            if (
                meta.get(b"selection") != path.stem.encode()
                or meta.get(b"revision") != report["revision"].encode()
                or source.schema_arrow.names != ["arxiv_id"]
                or source.metadata.num_rows != report["count"]
            ):
                raise Unavailable("Local match index did not pass its integrity check")
            ids = source.read(use_threads=False)
        db_path = Path(self.config["arxiv"]["database"])
        condition, params = query.filters()
        with warehouse(db_path, "arxiv") as db:
            db.register("hits", ids)
            db.execute("""
                CREATE TEMP TABLE chosen AS
                SELECT arxiv_id AS ref, year(submitted) AS year, title, primary_category,
                       abstract IS NOT NULL AS has_abstract, false AS flagged, has_text,
                       citation_count AS cites
                FROM papers SEMI JOIN hits USING(arxiv_id)
            """)
            if (
                db.execute("SELECT count(*) FROM chosen WHERE has_text").fetchone()[0]
                != report["count"]
            ):
                raise Unavailable("Body matches and reading database disagree")
            years = db.execute(
                f"SELECT year,count(*) FROM chosen WHERE {condition} GROUP BY year",
                params,
            ).fetchall()
            rows = db.execute(
                f"SELECT * FROM chosen WHERE {condition} ORDER BY {query.ordering} LIMIT ?",
                [*params, query.size],
            ).fetchall()
        return {
            "snapshot": report["revision"],
            "total": sum(n for _, n in years),
            "years": {str(year or "unknown"): n for year, n in years},
            "hits": [card("arxiv", row) for row in rows],
            "id_cache_hit": report["cache_hit"],
            "searched": report["scope"]["papers"],
        }

    def passage(self, ref, phrase="", start=0):
        source, value = identify(ref)
        if source != "arxiv":
            raise ValueError("PubMed supplies metadata and abstracts. No article body is installed")
        if not isinstance(phrase, str) or len(phrase) > 300 or type(start) is not int or start < 0:
            raise ValueError("Use a short literal phrase and a nonnegative character offset")
        root = self.text_folder()
        expected = root / "cache" / ("arxiv-" + quote(value, safe="")) / "paper.md"
        content = read_cached(tuple(self.mirror["read"]), value, expected)
        if start >= len(content) and start:
            raise ValueError("Offset is past the end of the text")
        match = re.compile(re.escape(phrase), re.I).search(content, start) if phrase else None
        if phrase and not match:
            return {"ref": ref, "length": len(content), "found": False}
        position = max(0, match.start() - 750) if match else start
        end = min(position + 6000, len(content))
        return {
            "ref": ref,
            "length": len(content),
            "start": position,
            "end": end,
            "found": True,
            "match": match.start() if match else None,
            "next": match.end() if match else end,
            "text": content[position:end],
        }


@lru_cache(maxsize=3)
def read_cached(command, value, expected):
    report = execute(list(command), args=[value])
    if (
        report["arxiv_id"] != value
        or report.get("requests", 0) != 0
        or Path(report["file"]).resolve() != expected
    ):
        raise Unavailable("Unexpected paper from the local reader")
    data = expected.read_bytes()
    if len(data) != report["text_bytes"]:
        raise Unavailable("Incomplete local text")
    return data.decode()
