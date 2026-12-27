"""Check and project the private OECD-WTO files. Cache only the fields used here."""

import gzip
import json
import logging
import os
import tempfile
import zipfile
from pathlib import Path

import duckdb
from market_calls import HERE, digest
from market_selection import LOCK, fingerprint, project, universe

from data.evidence import Text, anchors, normalized, read

FILES = HERE / "market-evidence.json"
QUERY = """
with keep as (
  select Year::integer y, Item_code i, Reporter r, Partner p, Flow f,
         Reported_value o, Final_value a, Final_value_methodology m, Balanced_value b
  from matrix
  where (Item_code in ('SI2','SH') or (
        Item_code in ('SI','S') and Year='2025' and Partner='WL'))
    and type_Reporter='c' and (type_Partner='c' or Partner='WL')
), panel as (
  select *, count(b) filter(where f='M' and p!='WL') over w n,
    sum(cast(b as decimal(34,14))) filter(where f='M' and p!='WL') over w total
  from keep
  window w as (partition by y,i,r)
)
select y,i,r,p,f,o,a,m,b,
       case when p='WL' and f='M' then n end n,
       case when p='WL' and f='M' then total::varchar end total
from panel
where (r in ('US','CN','IN','JP') and (f='X' or p='WL'))
 or (f='M' and p in ('US','CN','IN','JP','ROW','WL') and i in ('SI2','SH'))
 or (f='X' and i='SI2' and y=2020 and p!='WL')
order by y,i,r,p,f
"""


def verify(root):
    docs = read(FILES)["documents"]
    for f, d in docs.items():
        path = root / f
        if fingerprint(path) != d["sha256"]:
            raise ValueError(f)
        if f.endswith(".html"):
            p = Text()
            p.feed(path.read_bytes().decode("latin1"))
            p.close()
            body = normalized(" ".join(p.parts))
            if not all(normalized(mark["text"]) in body for mark in d["checks"]):
                raise ValueError(f)
        elif f.endswith(".pdf"):
            anchors(path, d, compact=True)
    with zipfile.ZipFile(root / "data.zip") as z:
        (name,) = (p for p in z.namelist() if p.endswith(".pdf"))
        if z.read(name) != (root / "method.pdf").read_bytes():
            raise ValueError("Embedded method changed")
    return sum(len(row.get("checks", ())) for row in docs.values())


def projection(root, cache=None):
    """A recomputation from the release needs no writable cache."""
    sha = read(LOCK)["source_sha256"]["data.zip"]
    key = digest([sha, QUERY, fingerprint(HERE / "market_selection.py"), duckdb.__version__])
    path = cache / f"markets-{key}.json.gz" if cache else None
    if path and path.exists():
        with gzip.open(path, "rt") as f:
            snapshot = json.load(f)
        if snapshot["key"] != key or digest(snapshot["rows"]) != snapshot["checksum"]:
            raise ValueError("Damaged cache")
        return snapshot["rows"]
    rows = project(root, QUERY, [])
    if not rows:
        raise ValueError("No matching rows")
    if path:
        path.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(
                gzip.compress(
                    json.dumps({"key": key, "checksum": digest(rows), "rows": rows}).encode(),
                    compresslevel=3,
                )
            )
        os.replace(tmp.name, path)
    return rows


def load(root, cache=None):
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    w = root / "services-markets/work"
    checks = verify(w)
    codes = universe(w)
    rows = projection(w, cache)
    print(
        f"Verified {len(read(FILES)['documents'])} inputs and {checks} passages, "
        f"projected {len(rows)} rows"
    )
    return codes, rows


if __name__ == "__main__":
    import sys

    load(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else None)
