"""A view-only DuckDB file. All table data, including derived results, stays in R2."""

import inspect
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from . import screen, snapshot
from .acquire import hash_file
from .snapshot import CREDIT, connect, digest, name, sql_string, views

# Version the binding independently of the XML parser. A new screen does not
# invalidate the basic catalog or change an old catalog's view definitions.
SCHEMA = 1


def study_path(key):
    recipe = digest([hash_file(Path(screen.__file__)), duckdb.__version__])
    return f"derived/{key}/{recipe}.parquet"


def catalog_path(key, studies):
    version = digest(
        [
            SCHEMA,
            inspect.getsource(views),
            inspect.getsource(snapshot.article_views),
            snapshot.STRIDE,
            CREDIT,
            duckdb.__version__,
            study_path(key) if studies else None,
        ]
    )
    return f"catalogs/{key}/{version}.duckdb"


def create(file, store, manifest, studies):
    """Build in RAM using a connection-only R2 secret. Persist no data tables."""
    key = name(manifest)
    if file.exists():
        raise ValueError("Catalog destination already exists")
    with connect(None, file) as db:
        store.attach(db)
        views(db, store.base, manifest["parts"])
        db.execute(f"""CREATE VIEW snapshot AS SELECT {sql_string(key)} AS id,
                   {sql_string(CREDIT)} AS credit, {str(studies)} AS has_studies""")
        if studies:
            db.read_parquet(store.base + study_path(key)).create_view("studies")
        if db.sql("SELECT count(*) FROM duckdb_tables() WHERE NOT internal").fetchall()[0][0]:
            raise ValueError("Unexpected stored data in catalog")
        if db.sql("SELECT count(*) FROM duckdb_secrets() WHERE persistent").fetchall()[0][0]:
            raise ValueError("Expected only temporary secrets")


def attach(db, uri, key, studies):
    db.execute(f"ATTACH {sql_string(uri)} AS pubmed (READ_ONLY)")
    db.execute("USE pubmed")
    if db.sql("SELECT id, has_studies FROM snapshot").fetchall()[0] != (key, studies):
        raise ValueError("Unexpected snapshot in R2 catalog")


def open_latest(db, store, key, required=False):
    """Use a catalog matching this snapshot, DuckDB version and view definitions."""
    for studies in (True, False):
        path = catalog_path(key, studies)
        if store.exists(path):
            attach(db, store.base + path, key, studies)
            return True
    if required:
        raise ValueError(f"No matching R2 catalog for {key}. Run warehouse catalog.")
    return False


def publish(store, manifest, studies=False):
    key = name(manifest)
    path = catalog_path(key, studies)
    if not store.exists(path):
        if studies and not store.exists(study_path(key)):
            raise ValueError("Build the study screen before binding it")
        with TemporaryDirectory(dir="/dev/shm", prefix="pubmed-catalog-") as folder:
            file = Path(folder) / "wrapper.duckdb"
            create(file, store, manifest, studies)
            # Reject a file containing any credential value before leaving RAM.
            data = file.read_bytes()
            if any(
                store.values[f"R2_{k}"].encode() in data
                for k in ("ACCOUNT_ID", "ACCESS_KEY_ID", "SECRET_ACCESS_KEY")
            ):
                raise ValueError("Unexpected private settings in catalog")
            print(f"Created view-only catalog, {len(data)} bytes", flush=True)
            store.preserve(file, path, key)
    uri = store.base + path
    with connect(None) as db:
        store.attach(db)
        attach(db, uri, key, studies)
        for relation in ["articles", *(["studies"] if studies else [])]:
            if not db.sql(f"SELECT pmid FROM {relation} LIMIT 1").fetchall():
                raise ValueError(f"Empty {relation} in remote catalog")
        print(f"Verified {uri}", flush=True)
    return uri
