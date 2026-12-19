"""Small grant ledgers for one fiscal year's new R01s."""

import json
import re
import sys
from pathlib import Path

from data.funding import catalog, extract, sources
from data.marts import digest
from data.marts.build import Node, loader_digest

HERE = Path(__file__).resolve().parent


def adjacent(year):
    return catalog.nearby(json.loads((HERE / "assistance-v1.json").read_bytes()), year)


def register(db, source, inputs):
    db.execute("SET VARIABLE fy = ?", [inputs["fy"]])
    if "adjacent_sha256" in inputs:
        subset = adjacent(inputs["fy"])
        if sources.identity(subset) != inputs["adjacent_sha256"]:
            raise ValueError("Changed neighboring grant releases")
        files = extract.paths(subset, source / "cache", deep=True, projection=inputs["projection"])
        db.read_parquet(files["actions"], hive_partitioning=False).create_view("adjacent")
        return
    actual = catalog.register(
        db,
        source / "cache",
        [HERE / k for k in inputs["releases"]],
        projection=inputs["projection"],
    )
    if actual != inputs["releases"]:
        raise ValueError("Changed grant releases")
    if "years_sha256" in inputs:
        key = inputs["years_sha256"]
        data = (source / "years" / f"funding-years-{key}.tsv").read_bytes()
        if digest(data) != key:
            raise ValueError("Changed PubMed year lookup")
        catalog.register_years(db, data)


def recipes(year, lookup):
    if lookup["fy"] != year or not re.fullmatch("[0-9a-f]{64}", lookup["years_sha256"]):
        raise ValueError("Expected a pinned PubMed year lookup for this fiscal year")
    common = {
        "fy": year,
        "projection": extract.recipe(),
        "loader_sha256": loader_digest(sys.modules[__name__], catalog),
    }

    def releases(*names):
        return {
            f"{name}-v1.json": sources.identity(json.loads((HERE / f"{name}-v1.json").read_bytes()))
            for name in names
        }

    def table(name, **inputs):
        return Node(
            name,
            (HERE / f"{name}.sql").read_text(),
            {**common, **inputs},
            register,
            () if name == "awards" else ("awards",),
        )

    return [
        table("awards", releases=releases(f"assistance-fy{year}", f"nih-projects-fy{year}")),
        table(
            "papers",
            releases=releases("nih-links"),
            pubmed=lookup["pubmed"],
            years_sha256=lookup["years_sha256"],
        ),
        table("neighbors", adjacent_sha256=sources.identity(adjacent(year))),
    ], {"fy": year, "through_year": 2025}
