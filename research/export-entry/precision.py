"""Compare raw RCA with RCA used only to resolve industry-model ties."""

import argparse
import hashlib
import json

import duckdb
from exporter_groups import membership
from persistence import refresh_outcomes
from threshold import HERE, LIMIT, inclusion, queues, reference, report

NAMES = ("tiebreak", "band", "exact", "industry")


def tiebreak(rows, rates):
    old = queues(rows, rates)
    keys = [
        (rates[(100 * (b + 1) + 10 * size + trend, s, p)], rca)
        for _, _, _, rca, b, size, trend, s, p, _, _ in rows
    ]
    corrected = inclusion(keys, [1] * len(rows), LIMIT)
    return [(new, b, e, i) for new, (i, b, e, _) in zip(corrected, old, strict=True)]


def compare(items, info, expected):
    output = {}
    for subset in next(iter(info.values())):
        selected = {k: v for k, v in items.items() if info[k][subset]}
        result = report(selected, NAMES)
        if subset == "all":
            for year, models in result["scores"].items():
                for name in NAMES[1:]:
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
    lock, items = reference(db, tiebreak)
    lock["extension"] = hashlib.sha256((HERE / "precision-protocol.md").read_bytes()).hexdigest()
    if freeze:
        return lock
    if lock != json.loads((HERE / "precision-lock.json").read_bytes()):
        raise ValueError("Ranking changed")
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
