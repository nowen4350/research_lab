"""Reconcile a derived aggregate, never treat it as a separate observation."""

import json
import sys
from pathlib import Path

import duckdb

from data.collections import cache


def reconcile(rows):
    previous = None
    result = []
    for year, primary, old, imports, exports, industry, lme, consumption in rows:
        stock = industry + lme
        if previous is not None:
            implied = consumption - old - imports + exports
            result.append([year, primary, implied, implied + stock - previous])
        previous = stock
    return result


if __name__ == "__main__":
    lock = json.loads(Path("data/collections/minerals-v1.json").read_text())
    with duckdb.connect(
        str(cache.database(Path(sys.argv[1]) / "source-cache", lock)), read_only=True
    ) as db:
        rows = db.execute("""WITH m AS (
        SELECT period, detail, cast(replace(raw,',','') as integer) v
        FROM minerals WHERE commodity='Aluminum' AND country='United States'
        AND section LIKE 'Salient%' AND unit='thousand metric tons'
        AND period BETWEEN '2021' AND '2025')
        SELECT period,
        sum(v) FILTER(detail='Production: Primary'),
        sum(v) FILTER(detail='Production: Secondary (from old scrap)'),
        sum(v) FILTER(detail='Imports for consumption: Crude and semi-fabricated products'),
        sum(v) FILTER(detail='Exports: Crude and semi-fabricated products'),
        sum(v) FILTER(detail='Stocks, yearend: Aluminum industry'),
        sum(v) FILTER(detail='Stocks, yearend: London Metal Exchange (LME), U.S. warehouses'),
        sum(v) FILTER(detail='Consumption, apparent')
        FROM m GROUP BY period ORDER BY period""").fetchall()
    if len(rows) != 5:
        raise ValueError("incomplete years")
    print(json.dumps(reconcile(rows), indent=2))
