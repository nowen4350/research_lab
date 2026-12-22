"""Check saved aggregate quantiles and replay a deterministic subset of model refits."""

import argparse
import json
from pathlib import Path

import duckdb
from atlas_forecast import (
    HERE,
    INPUT,
    MODELS,
    evaluate,
    panel,
    prepare,
    sample,
    summarize,
    weights,
)

CHECKS = (0, 1, 99, 999, 1000, 1999, 2499, 2999, 3333, 3999, 4499, 4999)


def indices(draws, stride=None):
    if draws != 5000:
        raise ValueError("Expected the 5,000-draw experiment")
    if stride is None:
        return CHECKS
    if stride < 1 or stride > draws:
        raise ValueError("Use a stride between one and the number of draws")
    return tuple(sorted(set(range(0, draws, stride)) | {draws - 1}))


def check(log=None, stride=None):
    output = json.loads((HERE / "forecast.json").read_bytes())
    draws = output["draws"]
    picks = indices(draws, stride)
    if output["release"] != INPUT or output["models"] != list(MODELS):
        raise ValueError("Changed input or model order")
    rows = None
    if log is not None:
        rows = [json.loads(line) for line in log.read_text().splitlines()]
        if len(rows) != draws or summarize(rows) != output["intervals"]:
            raise ValueError("Unexpected draw count or intervals")
    elif stride is not None:
        raise ValueError("Supply a private log to compare individual draws")
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        if panel(db) != output["coverage"]:
            raise ValueError("Coverage changed")
        dim = prepare(db)
        if list(dim) != output["dimensions"]:
            raise ValueError("Changed resampling units")
        if evaluate(db, weights(dim[0]), weights(dim[1]), True) != output["point"]:
            raise ValueError("Point estimates changed")
        if rows is not None:
            for i in picks:
                if sample(db, dim, i) != rows[i]:
                    raise ValueError(f"Refit {i} differs from saved log")
    return dict(
        point_checks=len(output["point"]),
        draws_checked=len(picks) if rows else 0,
        intervals_checked=len(output["intervals"]) if rows else 0,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--stride", type=int)
    print(json.dumps(check(**vars(parser.parse_args()))))
