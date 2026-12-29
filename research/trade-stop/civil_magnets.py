"""One physical reserve calculation. Do not convert the wider accounts into magnets."""

import argparse
import json
from fractions import Fraction
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLOW = HERE.parent / "reallocation" / "magnet_results.json"
LINE = Fraction(600000, 365)  # kg/day at a reported 600 t/year scale


def buffer(daily, lines, delay=0, horizon=180):
    """Continuous output in kg per day. Every daily cumulative demand must be covered."""
    if min(daily, lines, delay) < 0 or horizon <= 0:
        raise ValueError("Invalid service path")
    start = min(delay, horizon)
    return max(start * daily, horizon * daily - (horizon - start) * lines * LINE)


def physical():
    rows = json.loads(FLOW.read_text())["months"]
    report = {}
    for stamp, days in (("202410", 305), ("202510", 304), ("202610", 304)):
        row = rows[stamp]["nd"]
        if row["other_kg"] + row["china_kg"] != row["consumption_kg"]:
            raise ValueError("Inconsistent origin totals")
        all_in = Fraction(row["consumption_kg"], days)
        other = Fraction(row["other_kg"], days)
        report[stamp] = {}
        for name, floor, retained in (
            ("half", Fraction(1, 2), 1),
            ("unverified", Fraction(1, 2), 0),
            ("nine_tenths", Fraction(9, 10), 1),
            ("full", 1, 1),
        ):
            short = max(0, all_in * floor - retained * other)
            report[stamp][name] = {
                "extra_kg": ceil(180 * short),
                "line_equivalents": round(float(short / LINE), 4),
                "whole_lines": ceil(short / LINE),
                "opening_kg_if_four_delay_30": ceil(buffer(short, 4, 30)),
            }
    return report


def verify(root):
    from data.evidence import anchors, archived, read

    documents = read(HERE / "civil-inputs.json")["documents"]
    if set(documents) != {"stockpile", "commerce", "sales", "delay", "plan", "committed", "mp"}:
        raise ValueError("Missing civil reserve readings")
    for key, entry in documents.items():
        anchors(archived(root, key, entry), entry)
    print(
        len(documents),
        "readings and",
        sum(len(v["checks"]) for v in documents.values()),
        "passages",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        verify(args.evidence)
    else:
        print(json.dumps(physical(), indent=2))
