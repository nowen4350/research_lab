"""State-level event rates, no patient records."""

import hashlib
import json
import sys
from pathlib import Path

import duckdb

from data.collections import cache


def rates(root, year):
    lock = json.loads(Path("data/collections/health-medicare-v1.json").read_text())
    with duckdb.connect(str(cache.database(root / "source-cache", lock)), read_only=True) as db:
        pairs = db.execute(
            """SELECT BENE_GEO_DESC, CAST(IMGNG_EVNTS_PER_1000_BENES AS DOUBLE)
        FROM medicare_geography WHERE BENE_GEO_LVL='State' AND BENE_AGE_LVL='All'
        AND try_cast(BENE_GEO_CD AS INTEGER) BETWEEN 1 AND 56 AND YEAR=? ORDER BY 1""",
            [str(year)],
        ).fetchall()
    if len(pairs) != 51 or len(dict(pairs)) != 51 or not all(v and v > 0 for _, v in pairs):
        raise ValueError("expected states and DC")
    return dict(pairs)


def predict(start):
    return {
        s: [round(x * (1 + p / 100) ** 10, 5) for p in (0, -2, -1, 1, 2)] for s, x in start.items()
    }


def score(pred, actual):
    if pred.keys() != actual.keys():
        raise ValueError("geographies changed")
    return [
        dict(
            mae=round(sum(abs(row[i] - actual[s]) for s, row in pred.items()) / len(pred), 2),
            better=sum(
                abs(row[i] - actual[s]) < abs(row[0] - actual[s]) for s, row in pred.items()
            ),
        )
        for i in range(5)
    ]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    pred = predict(rates(root, 2014))
    digest = hashlib.sha256(json.dumps(pred, sort_keys=True).encode()).hexdigest()
    if sys.argv[2] == "freeze":
        print(digest)
    else:
        if digest != Path(__file__).with_suffix(".sha256").read_text().strip():
            raise ValueError("predictions differ")
        print(json.dumps(score(pred, rates(root, 2024)), indent=2))
