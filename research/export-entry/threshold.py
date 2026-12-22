"""How much can a ranking recover by starting close to the target?"""

import argparse
import hashlib
import json
from itertools import groupby

import duckdb
from product_leads import HERE, LIMIT, freeze, inclusion, report

METHODS = ("industry", "band", "exact", "uniform")


def queues(rows, rates):
    keys = [
        (100 * (b + 1) + 10 * size + trend, s, p) for _, _, _, _, b, size, trend, s, p, _, _ in rows
    ]
    n = len(rows)
    bands = inclusion([r[4] for r in rows], [1] * n, LIMIT)
    exact = inclusion([r[3] for r in rows], [1] * n, LIMIT)
    return [(rates[k], b, e, min(1, LIMIT / n)) for k, b, e in zip(keys, bands, exact, strict=True)]


def reference(db, ranker=queues):
    old, decisions = freeze(db)
    if old != json.loads((HERE / "leads-lock.json").read_bytes()):
        raise ValueError("Reference rankings changed")
    # Preserve all joins and exclusions. Carry the original identifier and continuous RCA too.
    sql = (HERE / "panel.sql").read_text()
    start = "SELECT a.country_id AS country"
    if sql.count(start) != 1:
        raise ValueError("Review panel projection")
    detail = sql.replace(start, "SELECT a.code,a.rca,a.country_id AS country")
    stream = db.execute(f"""SELECT cohort,country,code,rca,position_band,size_band,trend,sector,
                     proximity,crossed,substantial FROM ({detail}) WHERE cohort>1999
                     ORDER BY cohort,country,code""")

    def records():
        while chunk := stream.fetchmany(5000):
            yield from chunk

    result = {}
    check = hashlib.sha256()
    for key, block in groupby(records(), lambda r: r[:2]):
        rows = list(block)
        if len({r[2] for r in rows}) != len(rows):
            raise ValueError("Repeated product")
        rates = {r[:3]: w[0] for r, w in decisions[key]}
        weights = ranker(rows, rates)
        saved = []
        for row, w in zip(rows, weights, strict=True):
            check.update(json.dumps([key, row[2], w]).encode())
            y, z = row[-2:]
            saved.append(
                ((row[2], None, None, 1, int(y is not None), int(bool(y)), int(bool(z))), w)
            )
        result[key] = saved
    if decisions.keys() != result.keys():
        raise ValueError("Population mismatch")
    lock = dict(
        queues=len(result),
        products=sum(map(len, result.values())),
        decisions=check.hexdigest(),
        protocol=hashlib.sha256((HERE / "threshold-protocol.md").read_bytes()).hexdigest(),
    )
    return lock, result


def score(result):
    output = report(result, METHODS)
    old = json.loads((HERE / "leads.json").read_bytes())
    for y, models in output["scores"].items():
        for k in ("industry", "uniform"):
            if models[k] != old["scores"][y][k]:
                raise ValueError(f"Reference mismatch {y} {k}")
        u = models["uniform"]["hits"]
        models["fraction"] = {
            k: round((models[k]["hits"] - u) / (models["industry"]["hits"] - u), 6)
            for k in ("band", "exact")
        }
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        lock, assignments = reference(db)
    if args.freeze:
        print(json.dumps(lock, indent=2))
    else:
        if lock != json.loads((HERE / "threshold-lock.json").read_bytes()):
            raise ValueError("Ranking mismatch")
        print(json.dumps(score(assignments), indent=2))
