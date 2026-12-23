"""Which export breadth comparisons survive a change of scale or grouping?"""

import argparse
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product

from atlas_data import HERE, INPUTS, attach

COUNTRIES = ("CHN", "USA")
USD = (1, 10**6, 10**7, 10**8, 10**9)
BPS = (1, 10, 100)
RESULT = HERE / "breadth.json"


def compare(a, b, thresholds):
    """Check every positive threshold by testing the distinct positive endpoints.

    Counts with >= are constant above the preceding endpoint through the next one.
    Inputs are the smallest annual value for each code in a five-year window.
    """
    if not a or not b or len(a) != len(b):
        raise ValueError("Missing or mismatched classification")
    a, b = sorted(a), sorted(b)

    def counts(t):
        return [len(a) - bisect_left(a, t), len(b) - bisect_left(b, t)]

    wins = Counter()
    for t in set(a + b) - {0}:
        x, y = counts(t)
        wins["CHN" if x > y else "USA" if y > x else "tie"] += 1
    return {"counts": {str(t): counts(t) for t in thresholds}, "endpoint_wins": dict(wins)}


def measure(rows, codes, start=1995, stop=2025):
    """Treat missing code-years as no recorded exports. Also bound their influence."""
    if start >= stop or (stop - start) % 5 or not codes:
        raise ValueError("Expected complete five-year periods and a nonempty classification")
    headings = {code[:4] for code in codes}
    years = range(start, stop)
    universe = codes | headings
    data = defaultdict(dict)
    detail_totals = Counter()
    for country, year, code, value in rows:
        if country not in COUNTRIES or year not in years or code not in universe:
            raise ValueError("Unexpected export key")
        series = data[country, code]
        if year in series or not isinstance(value, int) or value < 0:
            raise ValueError("Repeated, missing or negative export value")
        series[year] = value
        if len(code) == 6:
            detail_totals[country, year, code[:4]] += value
    amounts = {}
    for country, year in product(COUNTRIES, years):
        for h in headings:
            if detail_totals[country, year, h] != data[country, h].get(year, 0):
                raise ValueError(f"Group mismatch {country} {year} {h}")
        total = sum(detail_totals[country, year, h] for h in headings)
        if not total:
            raise ValueError(f"No positive machinery exports {country} {year}")
        amounts[country, year] = total

    def window(c, group, end):
        floors, shares, missing, upper = [], [], 0, []
        for code in group:
            series = data[c, code]
            observed = [y for y in range(end - 4, end + 1) if y in series]
            missing += 5 - len(observed)
            vals = [series[y] for y in observed]
            floors.append(min(vals) if len(vals) == 5 else 0)
            shares.append(
                min(Fraction(10000 * series[y], amounts[c, y]) for y in observed)
                if len(vals) == 5
                else 0
            )
            upper.append(min(vals, default=max(USD)))
        return floors, shares, missing, [sum(x >= t for x in upper) for t in USD]

    results = {}
    for end, group in product(range(start + 4, stop, 5), (codes, headings)):
        a, b = [window(c, group, end) for c in COUNTRIES]
        common = {
            code
            for code in group
            if all(y in data[c, code] for c in COUNTRIES for y in range(end - 4, end + 1))
        }
        results[f"{end}/{len(next(iter(group)))}"] = {
            "codes": len(group),
            "complete_pairs": len(common),
            "missing": [a[2], b[2]],
            "usd": compare(a[0], b[0], USD),
            "bps": compare(a[1], b[1], BPS),
            "usd_upper": {str(t): [a[3][i], b[3][i]] for i, t in enumerate(USD)},
        }
    return results


def replay():
    import duckdb

    with duckdb.connect(config={"threads": 2, "memory_limit": "1GB"}) as db:
        attach(db, "atlas-v1")
        classification = db.execute("""
            SELECT product_hs92_code FROM base.product_hs92
            WHERE product_level='6' AND regexp_full_match(product_hs92_code, '(84|85)[0-9]{4}')
        """).fetchall()
        codes = {row[0] for row in classification}
        if len(codes) != len(classification) or len(codes) != 762:
            raise ValueError("Check HS92 dictionary coverage")
        rows = db.execute((HERE / "breadth.sql").read_text()).fetchall()
    return {
        "source": INPUTS["atlas-v1"],
        "countries": list(COUNTRIES),
        "rows": len(rows),
        "windows": measure(rows, codes),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = replay()
    if args.check:
        if result != json.loads(RESULT.read_bytes()):
            raise SystemExit("Changed export comparison")
        print(f"Reproduced {result['rows']} records and {len(result['windows'])} comparisons")
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
