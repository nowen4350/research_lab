"""Compose small versioned inputs for the PubMed studies."""

from pathlib import Path

from data.marts import connect
from data.marts.build import Node, loader_digest
from data.pubmed import mart_source

HERE = Path(__file__).resolve().parent
PRODUCTS = {
    "stats": ("stats",),
    "biliary": ("biliary",),
    "intervals": ("intervals",),
    "cited": ("cited",),
    "corrections": ("cited", "notices"),
}


def recipes(name, source, expected):
    topic = "biliary" if name == "biliary" else "stats"
    aliases = PRODUCTS[name]
    if expected is None:
        with connect() as db:
            snapshot = mart_source.metadata(db, source, topic)
    else:
        snapshot = expected["nodes"][aliases[0]]["inputs"]["snapshot"]
    inputs = {"topic": topic, "snapshot": snapshot, "loader_sha256": loader_digest(mart_source)}
    return [
        Node(alias, (HERE / f"{alias}.sql").read_text(), inputs, mart_source.register)
        for alias in aliases
    ], {}
