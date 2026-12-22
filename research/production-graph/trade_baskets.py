"""Separate 2020–24 trade values from 2025 copper output and simulated need."""

from treasury_inputs import HERE, results, source_lock

from data import marts
from data.collections import cache

CODES = {"740311", "740811", "850110", "850511", "853400", "8542"}


def validate(rows):
    expected = {(y, c) for y in range(2020, 2025) for c in CODES}
    if len(rows) != len(expected) or {(r["year"], r["code"]) for r in rows} != expected:
        raise ValueError("Incomplete product-year grid")
    if any(r["difference"] != 0 or not 0 <= r["cn"] < r["total"] for r in rows):
        raise ValueError("Bilateral values do not reconcile")


def run(root):
    with marts.connect() as db:
        for name, alias in [
            ("atlas", "core"),
            ("atlas-bilateral", "bilateral"),
            ("minerals", "resources"),
        ]:
            cache.attach(db, root / "source-cache", source_lock(name), alias)
        rows = results(db, (HERE / "partners.sql").read_text())
        validate(rows)
        copper = results(
            db,
            """
          SELECT country,split_part(detail,':',1) AS stage,
              replace(raw,',','')::INTEGER AS kt
          FROM resources.minerals
          WHERE chapter='COPPER' AND section='World Mine and Refinery Production and Reserves'
            AND period='2025' AND statistics='Production' AND unit='thousand metric tons'
            AND country IN ('World total','China','Chile')
          ORDER BY 1,2
        """,
        )
        if len(copper) != 6:
            raise ValueError("Unexpected copper series")
        return {"copper": copper, "us_imports": rows}
