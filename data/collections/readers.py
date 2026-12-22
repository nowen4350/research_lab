"""Pin the code behind each reader, so an edit cannot quietly reuse an older database."""

import inspect
import json
from pathlib import Path

from data.marts import digest, fingerprint
from data.marts.build import loader_digest

from . import (
    assembly,
    atlas,
    batpac,
    build,
    enduses,
    expansion,
    gleif,
    health,
    health_pmc,
    imaging,
    indicators,
    inputs,
    inventory_lca,
    markets,
    procurement,
    revisions,
    supply,
    trademarks,
)

PINS = json.loads(Path(__file__).with_name("readers.json").read_bytes())
# Readers inside build.py are pinned by function, so its dispatcher can grow freely.
FUNCTIONS = {"csv": build.delimited, "matrix": build.matrix, "logistics": build.logistics}
MODULES = {
    "assembly": (assembly,),
    "atlas": (atlas,),
    "batpac": (batpac,),
    "gleif": (gleif,),
    "imaging": (imaging, health_pmc),
    "indicator": (indicators,),
    "market": (markets,),
    "revision": (revisions,),
    "trademark": (trademarks,),
    "uslci": (inventory_lca,),
    **dict.fromkeys(("enduses", "yearbook"), (enduses,)),
    **dict.fromkeys(("trade", "works", "inventory", "patents"), (expansion,)),
    **dict.fromkeys(health.READERS, (health, health_pmc)),
    **dict.fromkeys(("codes", "benchmark", "energy", "mine_counts"), (inputs,)),
    **dict.fromkeys(("contracts", "subawards", "sample"), (procurement,)),
    **dict.fromkeys(("filers", "minerals"), (supply,)),
}


def implementation(reader):
    if reader in FUNCTIONS:
        return digest(inspect.getsource(FUNCTIONS[reader]).encode())
    return loader_digest(*MODULES[reader])


def current(group, catalog):
    """A CSV table also depends on the columns its catalog entry selects."""
    found = {name: implementation(name) for name in {s.reader for s in catalog.values()}}
    tables = {
        key: [s.member, s.delimiter, s.projection]
        for key, s in catalog.items()
        if s.reader == "csv"
    }
    if tables:
        found[f"csv/{group}"] = fingerprint(tables)
    return found


def revisions_for(group, catalog):
    """Return only readers revised since recipe 2, which keeps the original cache paths."""
    revised = {}
    for name, sha256 in sorted(current(group, catalog).items()):
        pin = PINS.get(name)
        if pin is None and name == f"csv/{group}":
            continue  # A private draft group. Tests require a pin for every published one.
        if pin is None or pin["sha256"] != sha256:
            raise ValueError(
                f"Reader {name} changed. In readers.json set its sha256 to {sha256}. Also raise "
                "its revision unless a full rebuild shows identical tables."
            )
        if pin["revision"] > 1:
            revised[name] = pin["revision"]
    return revised
