"""Read annual BACI flows without opening future members. Cache projections privately."""

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from zipfile import ZipFile

import duckdb
from tariff_inputs import HERE, bridge, geography

from data.evidence import read

US, CN, JP = 842, 156, 392
META = HERE / "target-inputs.json"
SQL = HERE / "trade_signal.sql"
MENU_FILES = ("baci.zip", "exp.xls", "co.zip", "county.zip", "fec.xlsx", "state.txt")
PRIVATE = Path(".local/trade_signal/v1")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inputs(root, files=MENU_FILES):
    docs = read(META)["documents"]
    result = {}
    for name in files:
        path = root / name
        if path.stat().st_size != docs[name]["bytes"] or sha(path) != docs[name]["sha256"]:
            raise ValueError(f"Changed source {name}")
        result[name] = docs[name]["sha256"]
    if not result:
        raise ValueError("No inputs")
    return result


class Route(NamedTuple):
    usd: int
    kg: int | None
    other_usd: int = 0
    other_kg: int = 0
    other_gap: int = 0
    via_usd: int | None = None
    via_kg: int | None = None


class World(NamedTuple):
    usd: int = 0
    kg: int = 0
    gap: int = 0


EMPTY = World()


@dataclass(frozen=True)
class Market:
    """A product and destination. Absent US route is zero only in a reporting market."""

    us: Route
    outside: dict[int, Route]
    kg: int
    usd: int
    gap: int
    world: World

    @classmethod
    def build(cls, routes, world=EMPTY):
        if not routes:
            raise ValueError("Unobserved product")
        others = {i: r for i, r in routes.items() if i != US}
        return cls(
            routes.get(US, Route(0, 0)),
            others,
            sum(r.kg or 0 for r in others.values()),
            sum(r.usd for r in others.values()),
            sum(r.usd for r in others.values() if r.kg is None),
            world,
        )


def project(conn, z, year, cache):
    """Pin either the original or the cached annual slice before using its rows."""
    path = cache / f"{year}.parquet"
    receipt = path.with_suffix(".json")
    if receipt.exists():
        record = read(receipt)
        if record["year"] != year or record["sha256"] != sha(path):
            raise ValueError(f"Damaged projection for {year}")
        return path
    with TemporaryDirectory(dir=cache) as work:
        source = Path(work) / "flows.csv"
        with z.open(f"BACI_HS17_Y{year}_V202601.csv") as f, source.open("wb") as out:
            head = f.readline()
            if head.strip() != b"t,i,j,k,v,q":
                raise ValueError("BACI header")
            out.write(head)
            shutil.copyfileobj(f, out, 1024 * 1024)
        temp = Path(work) / path.name
        conn.sql(SQL.read_text(), params={"filename": str(source), "year": year}).write_parquet(
            str(temp)
        )
        temp.replace(path)
        stamp = Path(work) / receipt.name
        stamp.write_text(json.dumps({"year": year, "sha256": sha(path)}))
        stamp.replace(receipt)
    return path


def annual(conn, path, buyer):
    """Retain absent versus unweighed routes. A repeated HS6/exporter is a failure."""
    rows = conn.execute(
        "SELECT k, i, usd, kg, other_usd, other_kg, other_gap, via_usd, via_kg, "
        "w_usd, w_kg, w_gap FROM read_parquet(?) WHERE j = ? ORDER BY k, i",
        [str(path), buyer],
    )
    market, routes, world = {}, {}, {}
    while chunk := rows.fetchmany(5000):
        for k, i, v, q, ov, oq, gap, uv, uq, wv, wq, wg in chunk:
            if k not in routes:
                routes[k] = {}
                world[k] = World(wv, wq, wg)
            if i in routes[k] or i == buyer:
                raise ValueError("Duplicate or internal route")
            routes[k][i] = Route(v, q, ov, oq, gap, uv, uq)
    if not routes:
        raise ValueError(f"No routes to {buyer}")
    for k, values in routes.items():
        market[k] = Market.build(values, world[k])
    return market


def menu(root, first):
    """Reproduce the original tariff menu from the 2017 observations and the Census bridge."""
    mapping, (geo, _) = bridge(root), geography(root)
    sold = {k for k, m in first.items() if m.us.usd > 0}
    matched = sold.intersection(mapping)
    codes = {k: mapping[k] for k in sorted(matched) if mapping[k] in geo}
    counts = len(sold), len(matched), len(codes), len(set(codes.values()))
    if counts != (4715, 3862, 3836, 282):
        raise ValueError("Tariff menu drift", counts)
    return codes


def panel(root, through, buyer=CN, private=PRIVATE):
    if through not in range(2017, 2025) or buyer not in (CN, JP):
        raise ValueError("Unknown vintage, market or horizon")
    files = inputs(root)
    key = hashlib.sha256(
        (files["baci.zip"] + sha(SQL) + sha(Path(__file__)) + duckdb.__version__).encode()
    ).hexdigest()
    cache = private / key
    cache.mkdir(parents=True, exist_ok=True)
    config = {"threads": 1, "memory_limit": "2GB", "temp_directory": str(cache / "tmp")}
    with ZipFile(root / "baci.zip") as z, duckdb.connect(config=config) as conn:
        years = {}
        for year in range(2017, through + 1):
            path = project(conn, z, year, cache)
            if year == 2017:
                china = annual(conn, path, CN)
                codes = menu(root, china)
            all_codes = china if buyer == CN and year == 2017 else annual(conn, path, buyer)
            years[year] = {k: all_codes[k] for k in codes if k in all_codes}
    return codes, years
