"""Seal queries for an external trade check without showing the policy or prior outcomes."""

import argparse
import hashlib
import json
import sys
from collections import Counter

import duckdb
from atlas_data import HERE
from followup_gaps import run

sys.path.insert(0, str(HERE.parent))
try:
    from archive_pin import save
finally:
    sys.path.pop(0)

PRIVATE = HERE.parents[1] / ".local/atlas/review-v1.jsonl"


def token(key):
    return hashlib.sha256(("trade-audit-v1/" + json.dumps(key)).encode()).hexdigest()


def select(records, control_count=120):
    groups = {"positive": [], "negative": [], "industry": [], "direct": []}
    mapping = {}
    for cohort, country, code, industry, direct, met, complete, iso in records:
        if industry == direct:
            continue
        key = cohort, country, code
        if key in mapping or not iso or len(code) != 4:
            raise ValueError("Review identity or code mismatch")
        if met is None:
            label = "industry" if industry > direct else "direct"
        elif complete == 3:
            label = "positive" if met else "negative"
        else:
            continue
        mapping[key] = iso
        groups[label].append(key)
    keys = []
    counts = {}
    for name, rows in groups.items():
        if name in ("positive", "negative"):
            if len(rows) < control_count:
                raise ValueError("Too few fully reported controls")
            rows = sorted(rows, key=token)[:control_count]
        counts[name] = len(rows)
        keys.extend(rows)
    requests = []
    for key in sorted(keys, key=token):
        y, c, code = key
        requests.append(
            dict(
                id=token(key),
                atlas_country=c,
                iso3=mapping[key],
                hs92=code,
                years=[y + 3, y + 4, y + 5],
            )
        )
    return requests, counts


def packet(db):
    audit = run(db)
    if json.loads(json.dumps(audit)) != json.loads((HERE / "gaps.json").read_bytes()):
        raise ValueError("Gap audit changed")
    rows = db.execute("""
        WITH complete AS (
            SELECT s.cohort,s.country_id,s.product_hs92_code,count(*) AS n
            FROM shortlists s JOIN base.hs92_country_product_year_4 t
              USING(country_id,product_hs92_code)
            WHERE year BETWEEN cohort+3 AND cohort+5
              AND export_rca IS NOT NULL AND export_value IS NOT NULL
            GROUP BY ALL
        )
        SELECT s.cohort,s.country_id,s.product_hs92_code,s.industry,s.direct,o.sustained,
               coalesce(c.n,0),l.country_iso3_code
        FROM shortlists s LEFT JOIN outcomes o USING(cohort,country_id,product_hs92_code)
        LEFT JOIN complete c USING(cohort,country_id,product_hs92_code)
        JOIN base.location_country l USING(country_id)
    """).fetchall()
    requests, counts = select(rows)
    if counts["industry"] != 120 or counts["direct"] != 368:
        raise ValueError("Incomplete unresolved set")
    raw = b"".join((json.dumps(r, sort_keys=True) + "\n").encode() for r in requests)
    by_year = Counter(str(r["years"][-1]) for r in requests)
    return raw, dict(
        digest=hashlib.sha256(raw).hexdigest(),
        rows=len(requests),
        groups=counts,
        countries=len({r["atlas_country"] for r in requests}),
        headings=len({r["hs92"] for r in requests}),
        end_years=dict(sorted(by_year.items())),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with duckdb.connect(config={"threads": 1, "memory_limit": "1GB"}) as db:
        raw, summary = packet(db)
    if args.write:
        if summary != json.loads((HERE / "review-lock.json").read_bytes()):
            raise ValueError("Packet changed")
        PRIVATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(PRIVATE, raw)
    print(json.dumps(summary, indent=2))
