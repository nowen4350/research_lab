"""Benchmark a spherical radius search. No site identifiers leave the process."""

import json
import math
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import duckdb

RADIUS_KM = 6371.0


def xyz(lat, lon):
    a, b = math.radians(lat), math.radians(lon)
    return math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)


def audit(coords, step=500, km=50):
    if not coords or step < 1 or not 0 <= km <= math.pi * RADIUS_KM:
        raise ValueError("Need coordinates, positive stride and a valid arc")
    points = [xyz(*point) for point in coords]
    chord = 2 * math.sin(km / (2 * RADIUS_KM))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE spatial USING rtree(id,x0,x1,y0,y1,z0,z1)")
        db.executemany(
            "INSERT INTO spatial VALUES(?,?,?,?,?,?,?)",
            ((i, x, x, y, y, z, z) for i, (x, y, z) in enumerate(points)),
        )
        probes = candidates = hits = 0
        for i in range(0, len(points), step):
            center = points[i]
            # R-tree boxes enclose the true coordinates. Refine with original doubles.
            bounds = [v for axis in center for v in (axis - chord, axis + chord)]
            shortlist = [
                j
                for (j,) in db.execute(
                    """
                SELECT id FROM spatial WHERE x1>=? AND x0<=? AND y1>=? AND y0<=?
                    AND z1>=? AND z0<=? AND id<>?""",
                    (*bounds, i),
                )
            ]
            selected = {j for j in shortlist if math.dist(center, points[j]) <= chord}
            full = {j for j, p in enumerate(points) if i != j and math.dist(center, p) <= chord}
            if selected != full:
                raise ValueError("Index disagrees with exhaustive radius search")
            probes += 1
            candidates += len(shortlist)
            hits += len(selected)
    return dict(
        points=len(points),
        probes=probes,
        exhaustive=probes * (len(points) - 1),
        candidates=candidates,
        hits=hits,
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from data import marts
    from data.collections import cache, release

    lock = json.loads((root / "data/collections/us-v1.json").read_text())
    if release.identity(lock) != "968feee54415b205528000884efa46beca2d3cce8df44e3a98549fe5b159305a":
        raise ValueError("Unexpected geography snapshot")
    with duckdb.connect() as conn:
        marts.attach(conn, cache.database(Path(sys.argv[1]), lock), "base")
        coords = conn.execute("SELECT latitude,longitude FROM base.points ORDER BY zcta").fetchall()
    print(audit(coords))
