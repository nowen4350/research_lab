"""USLCI process and flow records from the Federal LCA Commons JSON-LD export."""

import json
import re
from urllib.parse import quote
from urllib.request import urlopen

import pyarrow as pa

API = "https://api.nal.usda.gov/FederalLCACommonsapi/download/json/"
PREPARE = API + "prepare/National_Renewable_Energy_Laboratory/USLCI_Database_Public"


def groups(source):
    return {
        "uslci-v1": {
            "inventory": source(
                PREPARE,
                {
                    "processes": "process_id IS NOT NULL AND name IS NOT NULL",
                    "units": "unit_id IS NOT NULL AND factor>0 AND isfinite(factor)",
                    "flows": "flow_id IS NOT NULL AND kind IS NOT NULL",
                    "exchanges": "flow_id IS NOT NULL AND unit_id IS NOT NULL AND isfinite(amount)",
                },
                transport="uslci",
                reader="uslci",
            )
        }
    }


def download(source):
    # The public demo key is documented by USDA. Tickets expire and stay out of locks.
    with urlopen(source.url + "?api_key=DEMO_KEY", timeout=180) as response:
        ticket = response.read(512).decode().strip()
    if not re.fullmatch(r"[a-zA-Z0-9_@.-]{20,511}", ticket):
        raise ValueError("Invalid USLCI download ticket")
    with urlopen(API + quote(ticket) + "?api_key=DEMO_KEY", timeout=180) as response:
        data = response.read(source.max_bytes + 1)
    if not 0 < len(data) <= source.max_bytes:
        raise ValueError("Unexpected USLCI archive size")
    return data, {}


def records(archive, folder):
    seen = set()
    for name in archive.namelist():
        if name.startswith(folder + "/") and name.endswith(".json"):
            row = json.loads(archive.read(name))
            if row["@id"] in seen:
                raise ValueError(f"Duplicate record in {folder}")
            seen.add(row["@id"])
            yield row


def materialize(db, archive):
    units = [
        dict(
            unit_id=u["@id"],
            name=u["name"],
            group_id=g["@id"],
            dimension=g["name"],
            factor=float(u["conversionFactor"]),
            is_base=u.get("isRefUnit", False),
        )
        for g in records(archive, "unit_groups")
        for u in g["units"]
    ]
    if len({u["unit_id"] for u in units}) != len(units):
        raise ValueError("Duplicate unit")
    flows = [
        dict(flow_id=f["@id"], kind=f["flowType"], name=f["name"], category=f.get("category"))
        for f in records(archive, "flows")
    ]
    processes, exchanges = [], []
    for p in records(archive, "processes"):
        pid = p["@id"]
        processes.append(
            dict(
                process_id=pid,
                name=p["name"],
                version=p["version"],
                kind=p["processType"],
                location=p.get("location", {}).get("name"),
                category=p.get("category"),
                description=p.get("description"),
            )
        )
        if sum(bool(e.get("isQuantitativeReference")) for e in p["exchanges"]) != 1:
            raise ValueError(f"Expected one reference exchange in {pid}")
        for i, e in enumerate(p["exchanges"]):
            exchanges.append(
                dict(
                    process_id=pid,
                    ordinal=i,
                    internal_id=e["internalId"],
                    flow_id=e["flow"]["@id"],
                    unit_id=e["unit"]["@id"],
                    unit=e["unit"]["name"],
                    property_id=e["flowProperty"]["@id"],
                    amount=float(e["amount"]),
                    is_input=e["isInput"],
                    is_reference=e.get("isQuantitativeReference", False),
                    avoided=e.get("isAvoidedProduct", False),
                    formula=e.get("amountFormula"),
                    provider_id=e.get("defaultProvider", {}).get("@id"),
                )
            )
    for name, rows in (
        ("units", units),
        ("flows", flows),
        ("processes", processes),
        ("exchanges", exchanges),
    ):
        db.from_arrow(pa.Table.from_pylist(rows)).create(name)
    if db.sql("FROM exchanges ANTI JOIN flows USING(flow_id) LIMIT 1").fetchall():
        raise ValueError("Unresolved USLCI flow")
    if db.sql("FROM exchanges ANTI JOIN units USING(unit_id) LIMIT 1").fetchall():
        raise ValueError("Unresolved USLCI unit")
