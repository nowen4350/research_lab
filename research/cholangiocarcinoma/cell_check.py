"""Could these printed counts be rounded displays of the same underlying estimate?"""

import argparse
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
COUNTS = json.loads((HERE / "incidence.json").read_bytes())


def overlap(values):
    """Allow ties at either boundary. Preserve the precision of each printed value."""
    if len(values) < 2 or any(not re.fullmatch(r"\d+(?:\.\d+)?", s) for s in values):
        raise ValueError("Need at least two nonnegative decimal strings")
    bounds = []
    for raw in values:
        number = Decimal(raw)
        half = Decimal(1).scaleb(number.as_tuple().exponent) / 2
        bounds.append((number - half, number + half))
    left = max(lo for lo, _ in bounds)
    right = min(hi for _, hi in bounds)
    return [str(left), str(right)] if left <= right else None


def check_text(text, number):
    # Treat separators as grouping only in three-digit groups. Never match a
    # printed integer to the leading digits of a more precise value.
    cleaned = re.sub(r"(?<=\d)[,\u2009\u00a0\u202f ](?=\d{3}\b)", "", text)
    return bool(re.search(rf"(?<!\d)(?<!\d\.){re.escape(number)}(?!\d|\.\d)", cleaned))


def compare(records=None):
    graph = json.loads((HERE.parents[1] / "frontier/graphs/cca.source.json").read_bytes())
    used = {e["source"] for e in graph["links"] if e["target"] == COUNTS["dataset"]}
    abstracts = COUNTS["abstracts"]
    if not used.issuperset(abstracts):
        raise ValueError("Missing evidence of source use")
    if records:
        for paper, values in abstracts.items():
            record = json.loads((records / f"{paper}.json").read_bytes())
            if record["ref"] != paper or not all(
                check_text(record["abstract"], value) for value in values.values()
            ):
                raise ValueError(f"Check the printed numbers in {paper}")
    result = {}
    for year in ("1990", "2021"):
        printed = [years[year] for years in abstracts.values() if year in years]
        reference = COUNTS["reference"][year]
        number = Decimal(reference)
        result[year] = {
            "abstracts": len(printed),
            "abstracts_only": overlap(printed),
            "including_table": overlap([*printed, reference]),
            "reference": reference,
            "nearest_integer": int(number.to_integral_value(rounding=ROUND_HALF_UP)),
            "truncated_integer": int(number),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, help="Also check local pmid:ID.json records")
    print(json.dumps(compare(parser.parse_args().records), indent=2))
