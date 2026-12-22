"""Compare raw RCA with RCA used only to resolve industry-model ties."""

import argparse
import hashlib
import json
from typing import NamedTuple

import duckdb
from exporter_groups import membership
from persistence import refresh_outcomes
from product_leads import HERE, LIMIT, confirm, inclusion, report
from threshold import queues, reference


class Controls(NamedTuple):
    tiebreak: float
    band: float
    exact: float
    industry: float


def tiebreak(rows, rates):
    keys = [(rates[r.group], r.rca) for r in rows]
    corrected = inclusion(keys, [1] * len(rows), LIMIT)
    return [
        Controls(tiebreak=new, band=old.band, exact=old.exact, industry=old.industry)
        for new, old in zip(corrected, queues(rows, rates), strict=True)
    ]


def compare(items, info, expected):
    output = {}
    for subset in next(iter(info.values())):
        selected = {k: v for k, v in items.items() if info[k][subset]}
        result = report(selected, baseline="tiebreak", contrast="exact")
        if subset == "all":
            for year, models in result["scores"].items():
                for name in ("band", "exact", "industry"):
                    for key in ("slots", "missing", "hits", "large_hits"):
                        if models[name][key] != expected[year][name][key]:
                            raise ValueError("Reference changed")
        values = result["scores"]["all"]
        output[subset] = dict(
            yields={name: record["per_100"][0] for name, record in values.items()},
            gain=values["exact"]["per_100"][2:],
            resampled=result["exact_gain_intervals"][0],
            by_year={
                k: v["exact"]["per_100"][2] for k, v in result["scores"].items() if k != "all"
            },
            moved_by_tiebreak=values["industry"]["moved"],
        )
    return output


def run(db, freeze=False):
    lock, items = reference(db, tiebreak, "precision-lock.json")
    lock["extension"] = hashlib.sha256((HERE / "precision-protocol.md").read_bytes()).hexdigest()
    if freeze:
        return lock
    confirm(lock, "precision-lock.json")
    info, _ = membership(db, items)
    old = json.loads((HERE / "threshold.json").read_bytes())["scores"]
    single = compare(items, info, old)
    refresh_outcomes(db, items, 1_000_000)
    old = json.loads((HERE / "persistence.json").read_bytes())["1000000"]["scores"]
    return dict(single=single, sustained=compare(items, info, old))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        print(json.dumps(run(db, args.freeze), indent=2))
