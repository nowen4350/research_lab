"""US benchmark paths. Supply shares describe output, never a named contract."""

import argparse
import json
from contextlib import contextmanager
from fractions import Fraction as F
from pathlib import Path

from data import marts
from data.collections import cache
from data.evidence import read

HERE = Path(__file__).resolve().parent
LOCK = HERE.parents[1] / "data/collections/production-v1.json"
RESULT = HERE / "inputmap.json"
PROGRAM, HOST = "541511", "518200"
SECTORS = ("221100", "1111B0", "334413", PROGRAM, HOST, "511200")


def overlap(p, b):
    """Sharp possible producer fractions within a group of size b, given margins."""
    if not (0 <= p <= 1 and 0 < b <= 1):
        raise ValueError("Need a producer share and a positive group share")
    return max(F(0), (p + b - 1) / b), min(F(1), p / b)


def shifted(old, new, removed, added):
    """One requirement per original unit of demand, holding the price basis fixed."""
    if not (0 <= removed <= 1 and added >= 0 and old > 0 and new > 0):
        raise ValueError("Expected positive coefficients and nonnegative quantities")
    return (1 - removed) * old + added * new


@contextmanager
def benchmark(root):
    lock = read(LOCK)
    folder = root / "collections"
    cache.database(folder, lock, cache.verified_files(folder, lock))
    with marts.connect() as db:
        cache.attach(db, folder, lock)
        db.execute("SET enable_external_access=false")
        db.execute("SET lock_configuration=true")
        yield db


def edges(db, industry):
    """Return all positive purchases with the full set of possible domestic producers."""
    records = db.execute(
        """
        WITH producers AS (
          SELECT s.input_code, s.industry, i.title, s.amount,
                 sum(s.amount) OVER (PARTITION BY s.input_code) AS supplied
          FROM base.flows s JOIN base.industries i USING(industry)
          WHERE s.series='supply' AND s.amount>0
        )
        SELECT u.input_code, u.input_title, u.amount,
               s.industry, s.title, s.amount, s.supplied
        FROM base.flows u LEFT JOIN producers s USING(input_code)
        WHERE u.series='purchases' AND u.amount>0 AND u.industry=?
        ORDER BY u.amount DESC, u.input_code, s.amount DESC, s.industry
    """,
        [industry],
    ).fetchall()
    if (
        not records
        and not db.execute("SELECT 1 FROM base.industries WHERE industry=?", [industry]).fetchall()
    ):
        raise ValueError(f"Unknown industry {industry}")
    return records


def sources(db, commodity):
    rows = db.execute(
        """
        SELECT f.industry, i.title, f.amount
        FROM base.flows f JOIN base.industries i USING(industry)
        WHERE f.series='supply' AND f.input_code=? AND f.amount>0
        ORDER BY f.amount DESC, f.industry
    """,
        [commodity],
    ).fetchall()
    if not rows:
        raise ValueError(f"No positive recorded supply for {commodity}")
    total = sum(int(r[2]) for r in rows)
    if any(v != int(v) for _, _, v in rows):
        raise ValueError("Changed unit precision")
    return total, [(code, title, int(v), F(int(v), total)) for code, title, v in rows]


def coefficients(db, code):
    result = {}
    for key, value in db.execute(
        """
        SELECT industry, amount FROM base.flows
        WHERE series='requirements' AND industry IN (?,?) AND input_code=?
    """,
        [PROGRAM, HOST, code],
    ).fetchall():
        result[key] = F(str(value))
    return result[PROGRAM], result[HOST]


def extract(db):
    counts = db.execute("""
        SELECT series, count(*), countif(amount>0),countif(amount=0),
               countif(amount<0),countif(amount IS NULL)
        FROM base.flows GROUP BY series ORDER BY series
    """).fetchall()
    if len(counts) != 3 or any(all_cells != 402**2 for _, all_cells, *_ in counts):
        raise ValueError("Missing sector pairs")
    data = {
        "cells_positive_zero_negative_blank": {k: nums for k, *nums in counts},
        "supply": {},
        "requirements": {},
        "paths": {},
    }
    for code in SECTORS:
        total, rows = sources(db, code)
        data["supply"][code] = dict(
            total_m=total, industries=len(rows), largest=rows[0][0], largest_m=rows[0][2]
        )
        data["requirements"][code] = [str(x) for x in coefficients(db, code)]
    for industry in PROGRAM, HOST:
        activity = {}
        for code, _, value, maker, _, _, _ in edges(db, industry):
            group = activity.setdefault(code, {"use": int(value), "makers": 0})
            group["makers"] += int(maker is not None)
        data["paths"][industry] = dict(
            inputs=len(activity),
            alternatives=sum(a["makers"] for a in activity.values()),
            no_producer=sum(a["makers"] == 0 for a in activity.values()),
            hosting_m=activity[HOST]["use"],
            power_m=activity["221100"]["use"],
        )
    return data


def report(raw):
    response = {}
    for code, (u, v) in raw["requirements"].items():
        p, h = F(u), F(v)
        after = shifted(p, h, F(1, 2), F(1, 8))
        response[code] = {
            "break_even": str(p / h),
            "change_pct": round(float(100 * (after / p - 1)), 5),
            "volume_break_even": str(p / after),
        }
    supply = raw["supply"][PROGRAM]
    p = F(supply["largest_m"], supply["total_m"])
    return {
        "benchmark": raw,
        "half_removed_eighth_added": response,
        "programming_one_percent_group": [float(x) for x in overlap(p, F(1, 100))],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="private directory containing collections/")
    parser.add_argument("--industry", help="buyer industry code")
    parser.add_argument("--commodity", help="supply code, optionally filter purchases")
    parser.add_argument("--group", type=F, help="hypothetical share of national output")
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--print-json", action="store_true")
    args = parser.parse_args()
    if args.limit <= 0 or (args.group is not None and (not args.commodity or args.industry)):
        parser.error("Use a positive limit and --group only with a supply lookup")
    if args.industry or args.commodity:
        if not args.root:
            parser.error("Lookups need --root")
        with benchmark(args.root) as db:
            if args.industry:
                records = [
                    row
                    for row in edges(db, args.industry)
                    if not args.commodity or row[0] == args.commodity
                ]
                if not records:
                    parser.error("No positive purchase found. Absence is unresolved.")
                print("US 2017. Repeated purchase values describe alternatives. Never sum them.")
                print("commodity | use ($m) | possible industry | recorded output share")
                for code, title, value, maker, label, produced, total in records[: args.limit]:
                    candidate = (
                        f"{maker} {label} | {produced / total:.2%}" if maker else "unresolved | ?"
                    )
                    print(f"{code} {title} | {value:g} | {candidate}")
                print(f"{len(records)} rows before limit")
            else:
                total, rows = sources(db, args.commodity)
                print(f"US 2017. {len(rows)} industries. Supply {total} million dollars.")
                for code, title, mass, p in rows[: args.limit]:
                    desc = ""
                    if args.group is not None:
                        lo, hi = overlap(p, args.group)
                        desc = f" | group range {float(lo):.2%} to {float(hi):.2%}"
                    print(f"{code} {title} | {mass} | {float(p):.2%}{desc}")
        return
    if args.root:
        with benchmark(args.root) as db:
            actual = report(extract(db))
    else:
        actual = report(read(RESULT)["benchmark"])
    if args.print_json:
        print(json.dumps(actual, indent=2))
    elif actual != read(RESULT):
        raise ValueError("Results changed")
    else:
        print(
            "Checked 6 input comparisons and 1 allocation range"
            + (" from 484812 BEA cells" if args.root else " from recorded aggregates")
        )


if __name__ == "__main__":
    main()
