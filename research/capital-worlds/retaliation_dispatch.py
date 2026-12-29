"""Implied monthly arrivals from Brazil, with no reported arrival observations."""

import csv
import json

import duckdb
from retaliation_beef_plan import API, LOCK
from retaliation_data import HERE, digest, sha
from retaliation_inputs import check

DIR = "retaliation-transfer/v1/dispatch"
MDIC = HERE / "retaliation-dispatch-inputs.json"
SEAL = HERE / "retaliation-alignment-lock.json"
METHODS = ("retaliation-alignment.md", "retaliation_dispatch.py", LOCK.name, MDIC.name)
BR = 76
LAGS = {
    "same": (0,),
    "one": (1,),
    "two": (2,),
    "three": (3,),
    "one_two": (1, 2),
    "two_three": (2, 3),
}
YEARS = (2023, 2024, 2025)
PERIODS = [y * 100 + m for y in YEARS for m in range(1, 13)]
SQL = """
SELECT left(CO_NCM,6) AS product, CO_MES::INT AS month_id,
       count(*) AS n, sum(KG_LIQUIDO::bigint) AS kg,
       count(*) FILTER (CO_ANO::int<>$year OR KG_LIQUIDO IS NULL OR KG_LIQUIDO::bigint<0
                        OR NOT regexp_full_match(CO_NCM, '[0-9]{8}')) AS bad
FROM read_csv($file, delim=';', all_varchar=true)
WHERE CO_PAIS='160' AND left(CO_NCM,6) IN (SELECT unnest($codes))
GROUP BY product, month_id ORDER BY product, month_id
"""


def shipments(root, codes):
    folder = root / DIR
    docs = json.loads(MDIC.read_bytes())["documents"]
    check(folder, list(docs), docs)
    layout = (folder / "mdic.html").read_text()
    if "CO_MES; CO_NCM; CO_UNID; CO_PAIS" not in layout or any(
        row["url"] not in layout for name, row in docs.items() if name != "mdic.html"
    ):
        raise ValueError("Check MDIC data specification")
    with (folder / "PAIS.csv").open(encoding="latin1") as f:
        ids = {r["CO_PAIS"]: r["CO_PAIS_ISOA3"] for r in csv.DictReader(f, delimiter=";")}
    if ids["160"] != "CHN" or ids["249"] != "USA":
        raise ValueError("Wrong destination")
    months = {}
    n = 0
    with duckdb.connect(config={"threads": 1}) as db:
        for year in (2022, *YEARS):
            file = folder / f"EXP_{year}.csv"
            found = set()
            for k, m, count, kg, bad in db.execute(
                SQL, {"file": str(file), "year": year, "codes": codes}
            ).fetchall():
                if (
                    bad
                    or k not in codes
                    or not 1 <= m <= 12
                    or kg < 0
                    or (k, year * 100 + m) in months
                ):
                    raise ValueError("Invalid shipment aggregation")
                n += count
                found.add(m)
                months[k, year * 100 + m] = kg
            if len(found) != 12:
                raise ValueError("Missing dispatch months")
    return months, n


def previous(t, n):
    year, month = divmod(t, 100)
    if not 1 <= month <= 12 or not 0 <= n <= 3:
        raise ValueError("Invalid lag")
    return 100 * year + month - n if month > n else 100 * (year - 1) + 12 + month - n


def calendar(codes, records):
    # Store twice kg to keep exact integers in the adjacent month averages.
    return {
        name: {
            k: [
                sum(records.get((k, previous(t, j)), 0) for j in shifts) * (2 // len(shifts))
                for t in PERIODS
            ]
            for k in codes
        }
        for name, shifts in LAGS.items()
    }


def stamp(root, codes):
    if digest(codes) != json.loads(LOCK.read_bytes())["goods_sha256"]:
        raise ValueError("Unexpected products")
    data, n = shipments(root, codes)
    grid = calendar(codes, data)
    return {
        "methods": {k: sha(HERE / k) for k in METHODS},
        "rows": n,
        "series": len(data),
        "cells": len(grid) * len(codes) * len(PERIODS),
        "months": PERIODS,
        "sha256": digest(grid),
    }, grid


def validate(root, codes):
    actual, grid = stamp(root, codes)
    if actual != json.loads(SEAL.read_bytes()):
        raise ValueError("Changed calendar or mass")
    return grid


def queries(codes):
    if digest(codes) != json.loads(LOCK.read_bytes())["goods_sha256"]:
        raise ValueError("Unexpected request")
    for t in PERIODS[:24]:
        yield (
            f"arrival-{t}.json",
            API
            + f"M/HS?period={t}&reporterCode=156&cmdCode="
            + ",".join(codes)
            + f"&flowCode=M&partnerCode=0,{BR}&includeDesc=true",
            t,
        )
