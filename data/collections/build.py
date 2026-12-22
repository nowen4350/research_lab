"""Create a disposable DuckDB file from the verified compressed release."""

import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
import openpyxl
import pyarrow as pa

from . import enduses, expansion, health, inputs, inventory_lca, revisions
from .catalog import RECIPE, US
from .fetch import DELTAS


def matrix(archive):
    for prefix, kind in [("IxI_TR", "requirements"), ("Supply_", "supply"), ("Use_", "use")]:
        (name,) = [
            n
            for n in archive.namelist()
            if n.startswith(prefix) and n.endswith("1997-2023_Summary.xlsx")
        ]
        book = openpyxl.load_workbook(
            io.BytesIO(archive.read(name)), read_only=True, data_only=True
        )
        rows = list(book["2023"].values)
        book.close()
        codes = rows[5][2:73]
        if len(set(codes)) != 71 or list(codes) != [r[0] for r in rows[7:78]]:
            raise ValueError(f"Unexpected matrix layout in {name}")
        for row in rows[7:78]:
            for i, code in enumerate(codes, 2):
                cell = row[i]
                yield dict(
                    series=kind,
                    row_code=str(row[0]),
                    row_name=row[1],
                    industry=str(code),
                    industry_name=rows[6][i],
                    raw=str(cell),
                    amount=float(cell) if isinstance(cell, (float, int)) else None,
                )


def logistics(db, archive, scratch):
    db.execute("CREATE TABLE items (operation VARCHAR, niin VARCHAR)")
    db.execute("CREATE TABLE changes (series VARCHAR, operation VARCHAR, lines BIGINT)")
    records = []
    for name in DELTAS:
        with ZipFile(io.BytesIO(archive.read(name))) as changes:
            base = "cage_code" if "CAGE" in name else "niin"
            for suffix in ("add", "chg", "del"):
                data = changes.read(f"IMD/TabDB/PUB_LOG/Temp/{base}.{suffix}")
                records.append((base, suffix, len(data.splitlines())))
                if base == "niin" and data:
                    source = Path(scratch) / suffix
                    source.write_bytes(data)
                    db.execute(
                        """INSERT INTO items SELECT ?, niin FROM
                        read_csv(?, header=false, columns={'niin':'VARCHAR'})""",
                        [suffix, str(source)],
                    )
    db.executemany("INSERT INTO changes VALUES (?, ?, ?)", records)


def delimited(db, key, archive, source, scratch):
    path = Path(scratch) / ("source.csv.gz" if source.member.endswith(".gz") else "source.csv")
    path.write_bytes(archive.read(source.member))
    db.read_csv(str(path), delimiter=source.delimiter, header=True, all_varchar=True).project(
        source.projection
    ).create(key)


def materialize(db, key, archive, source, scratch):
    if source.reader == "atlas":
        from . import atlas

        return atlas.materialize(db, key, archive, source, scratch)
    if source.reader == "indicator":
        from . import indicators

        return indicators.materialize(db, key, archive, source)
    if source.reader == "imaging":
        from . import imaging

        return imaging.materialize(db, key, archive, source, scratch)
    if source.reader == "market":
        from . import markets

        return markets.materialize(db, key, archive, scratch)
    if source.reader == "batpac":
        from . import batpac

        return batpac.materialize(db, archive, source)
    if source.reader == "assembly":
        from . import assembly

        return assembly.materialize(db, key, archive, source, scratch)
    if source.reader == "uslci":
        return inventory_lca.materialize(db, archive)
    if source.reader == "revision":
        return revisions.materialize(db, key, archive, source)
    if source.reader in {"enduses", "yearbook"}:
        return enduses.materialize(db, key, archive, source, scratch)
    if source.reader in {"codes", "benchmark", "energy", "mine_counts"}:
        return inputs.materialize(db, archive, source.reader, scratch)
    if source.reader in {"filers", "minerals"}:
        from . import supply

        supply.materialize(db, source, archive, scratch)
    elif source.reader == "gleif":
        from . import gleif

        gleif.materialize(db, key, archive, scratch)
    elif source.reader == "trademark":
        from . import trademarks

        trademarks.materialize(db, key, archive, scratch)
    elif source.reader == "sample":
        from .procurement import load_sample

        load_sample(db, archive)
    elif source.reader in health.READERS:
        health.materialize(db, key, archive, source)
    elif source.reader in {"contracts", "subawards"}:
        from .procurement import read_files

        read_files(db, key, archive, scratch)
    elif source.reader == "trade":
        expansion.trade(db, archive)
    elif source.reader == "works":
        expansion.works(db, archive)
    elif source.reader == "inventory":
        expansion.inventory(db, archive)
    elif source.reader == "patents":
        expansion.patents(db, archive, scratch)
    elif source.reader == "matrix":
        db.from_arrow(pa.Table.from_pylist(list(matrix(archive)))).create(key)
    elif source.reader == "logistics":
        logistics(db, archive, scratch)
    elif source.reader == "csv":
        delimited(db, key, archive, source, scratch)
    else:
        raise ValueError(f"Unknown reader for {key}")


def build(files, target, release, catalog=US):
    # Large Atlas CSVs can exceed the RAM-backed system temporary directory.
    disk = str(target) != ":memory:" and any(s.reader == "atlas" for s in catalog.values())
    with (
        TemporaryDirectory(dir=Path(target).parent if disk else None) as scratch,
        duckdb.connect(str(target), config={"threads": 2}) as db,
    ):
        db.execute(
            "CREATE TABLE provenance AS SELECT ? AS release_id, ? AS recipe", [release, RECIPE]
        )
        for key, path in files.items():
            with ZipFile(path) as archive:
                materialize(db, key, archive, catalog[key], scratch)
        if any(s.reader == "benchmark" for s in catalog.values()):
            inputs.crosswalk(db)
        return check(db, catalog)


def check(db, catalog=US):
    counts = {}
    for source in catalog.values():
        for table, predicate in source.checks.items():
            total, valid = db.execute(
                f"SELECT count(*), count(*) FILTER (WHERE {predicate}) FROM {table}"
            ).fetchone()
            if not valid or (table not in source.allow_partial and total != valid):
                raise ValueError(f"{table} has {valid} valid rows of {total}")
            counts[table] = total
    if {"business", "health"} <= catalog.keys():
        counts["matched_counties"] = db.execute("""
            SELECT count(DISTINCT county_fips) FROM business SEMI JOIN health USING (county_fips)
            WHERE naics='------'
        """).fetchone()[0]
        if not counts["matched_counties"]:
            raise ValueError("No matching counties")
    return counts
