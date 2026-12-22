"""How much can a ranking recover by starting close to the target?"""

import argparse
import hashlib
import json
from itertools import groupby
from typing import NamedTuple

import duckdb
from product_leads import HERE, LIMIT, bind, confirm, freeze, inclusion, report


class Sorts(NamedTuple):
    industry: float
    band: float
    exact: float
    uniform: float


class Candidate(NamedTuple):
    cohort: int
    country: int
    code: str
    rca: float
    band: int
    basis: int
    sector: str
    proximity: int
    crossed: bool | None
    substantial: bool | None

    @property
    def group(self):
        """The features shared by every product with one model score."""
        return self.basis, self.sector, self.proximity


def queues(rows, rates):
    n = len(rows)
    bands = inclusion([r.band for r in rows], [1] * n, LIMIT)
    exact = inclusion([r.rca for r in rows], [1] * n, LIMIT)
    return [
        Sorts(industry=rates[r.group], band=b, exact=e, uniform=min(1, LIMIT / n))
        for r, b, e in zip(rows, bands, exact, strict=True)
    ]


def reference(db, ranker=queues, name="threshold-lock.json"):
    old, decisions = freeze(db)
    confirm(old, "leads-lock.json")
    stream = db.execute("""SELECT cohort,country,code,rca,position_band,basis,sector,
                     proximity,crossed,substantial FROM panel WHERE cohort>1999
                     ORDER BY cohort,country,code""")

    def records():
        while chunk := stream.fetchmany(5000):
            yield from map(Candidate._make, chunk)

    result = {}
    policies = None
    check = hashlib.sha256()
    for key, block in groupby(records(), lambda r: r[:2]):
        rows = list(block)
        if len({r.code for r in rows}) != len(rows):
            raise ValueError("Repeated product")
        rates = {r[:3]: w.industry for r, w in decisions[key]}
        weights = ranker(rows, rates)
        saved = []
        for row, w in zip(rows, weights, strict=True):
            if policies is None:
                policies = w._fields
            elif w._fields != policies:
                raise ValueError("Policy names or order changed within the ranking")
            check.update(json.dumps([key, row.code, w]).encode())
            y, z = row.crossed, row.substantial
            saved.append(
                ((row.code, None, None, 1, int(y is not None), int(bool(y)), int(bool(z))), w)
            )
        result[key] = saved
    if not policies or decisions.keys() != result.keys():
        raise ValueError("Population mismatch")
    lock = dict(
        queues=len(result),
        products=sum(map(len, result.values())),
        decisions=check.hexdigest(),
        protocol=hashlib.sha256((HERE / "threshold-protocol.md").read_bytes()).hexdigest(),
    )
    return bind(lock, name, policies), result


def score(result):
    output = report(result, baseline="industry", contrast="exact")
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
        confirm(lock, "threshold-lock.json")
        print(json.dumps(score(assignments), indent=2))
