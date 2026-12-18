"""Check printed numerator, denominator and percentage triples using exact rounding bounds."""

import argparse
import json
import re
from fractions import Fraction as F
from math import ceil, floor
from pathlib import Path
from xml.etree import ElementTree

# Explicit counts in the selected abstracts. Omit the ECOG category pair (PMID 35242226).
REPORTS = {
    18338129: [(1, 23, "43")],
    29247982: [(36, 48, "97.3"), (14, 192, "63.6")],
    31231470: [(5, 17, "34.5")],
    31446465: [(30, 146, "34")],
    34102690: [(2, 4, "11.1")],
    41955548: [(37, 54, "84.6"), (69, 85, "72.6")],
}


def review_sql():
    """Show the candidates behind the aggregate result to a local reader."""
    path = Path(__file__).resolve().parents[1] / "cholangiocarcinoma" / "reported_percentages.sql"
    prefix, _ = path.read_text().split("-- Aggregate output\n")
    return (
        prefix
        + """SELECT p.pmid, year, scope, num, den, units, scale,
       round(100.0 * num / den, 3) AS implied, units / scale AS printed
FROM papers p JOIN compared USING(pmid) WHERE gap >= 5 * den * scale
ORDER BY year DESC, p.pmid DESC, num DESC;"""
    )


def span(low, high):
    return [] if high is not None and low > high else [low, high]


def compatible(n, d, percent):
    """Closed intervals tolerate either convention for ties. None means no finite maximum."""
    if not (0 <= n <= d and d > 0 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", percent)):
        raise ValueError("Expected a count, positive denominator and unsigned percentage")
    p = F(percent)
    if p > 100:
        raise ValueError("A percentage of individuals cannot exceed 100")
    half = F(1, 2 * 10 ** len(percent.partition(".")[2]))
    low, high = max(F(0), p - half) / 100, min(F(100), p + half) / 100
    return {
        "implied_pct": round(100 * n / d, 4),
        "fits": low <= F(n, d) <= high,
        "numerators_at_fixed_denominator": span(ceil(low * d), floor(high * d)),
        "denominators_at_fixed_numerator": span(
            max(1, ceil(n / high)), floor(n / low) if low else None
        ),
    }


def check_tables(path):
    """Two routes through the tables for the pathology reporting example."""
    root = ElementTree.parse(path)

    def values(table, label):
        for tr in root.findall(f".//table-wrap[@id='{table}']//tr"):
            cells = [" ".join("".join(c.itertext()).split()) for c in tr]
            if cells and cells[0] == label:
                return [tuple(map(int, m)) for m in re.findall(r"(\d+)/(\d+)", " ".join(cells[1:]))]
        raise ValueError("Missing source table row")

    (reported, total), _ = values("Tab3", "Vasoinvasive growth")
    (a, n), (b, m) = values("Tab4", "Vasoinvasive growth missing")
    if (total - reported, total, a + b, n + m) != (50, 146, 50, 146):
        raise ValueError("The two table reconstructions changed")


def audit(folder=None):
    if folder:
        ecog = json.loads((folder / "35242226.json").read_bytes())
        if (
            ecog["ref"] != "pmid:35242226"
            or "ECOG performance status 0/1 (63.4%)" not in ecog["abstract"]
        ):
            raise ValueError("Recheck the status categories in 35242226")
    for pmid, rows in REPORTS.items():
        if folder:
            record = json.loads((folder / f"{pmid}.json").read_bytes())
            if record["ref"] != f"pmid:{pmid}" or record["flagged"]:
                raise ValueError(f"Check source metadata for {pmid}")
        for n, d, p in rows:
            if folder:
                pattern = (
                    rf"\b{n}\s*/\s*{d}\s*(?:patients|assessments)?\s*\(\s*{re.escape(p)}\s*%\)"
                )
                if not re.search(pattern, record["abstract"]):
                    raise ValueError(f"Review the printed values for {pmid}")
            if compatible(n, d, p)["fits"]:
                raise ValueError(f"Expected a review signal in {pmid}")
    if not compatible(146 - 96, 146, "34")["fits"] or (23 + 27, 41 + 105) != (50, 146):
        raise ValueError("Recheck the pathology counts")
    if folder:
        check_tables(folder / "PMC6828829.xml")
    return sum(map(len, REPORTS.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triple", nargs="*", help="Numerator, denominator, printed percent")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--records", type=Path, help="Verify local PubMed JSON and PMC6828829.xml")
    mode.add_argument("--review-sql", action="store_true", help="Print SQL for the nine large gaps")
    args = parser.parse_args()
    if args.triple:
        if len(args.triple) != 3 or args.records or args.review_sql:
            parser.error("Give three numbers, --review-sql or --records DIR")
        a, b, label = args.triple
        print(json.dumps(compatible(int(a), int(b), label), indent=2))
    elif args.review_sql:
        print(review_sql())
    else:
        count = audit(args.records)
        print(f"Verified {count} arithmetic discrepancies from {len(REPORTS)} reports.")
        if args.records:
            print("Checked all seven source abstracts and two full-text table rows.")
