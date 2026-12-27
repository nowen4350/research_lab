"""Reconcile an emergency factory roster with a fixed level of food service."""

import argparse
from fractions import Fraction
from math import ceil
from pathlib import Path

from bottleneck_data import HERE, verify

from data.evidence import read


def needed(away, productivity, aligned):
    """Minimum whole hours of original weekly service under continuous coverage."""
    if type(away) is not int or away < 0 or productivity < 0 or not 0 <= aligned <= 100:
        raise ValueError("Check absent hours, productivity gain and usable share")
    if away == 0:
        return 0
    if not productivity or not aligned:
        return None
    # A 10 percent productivity gain frees 1/11, not 1/10, of covered hours.
    freed = Fraction(productivity, 100 + productivity) * Fraction(aligned, 100)
    return ceil(away / freed)


def comparison(example):
    rows = {}
    for kind in ("rush", "schedule"):
        plan = example[kind]
        peak = plan["peak_prior_weekly_hours"]
        rows[kind] = {
            "post_days": plan["post_days"],
            "peak": peak,
            "hours": plan["prior_hours_displaced"],
            "all": needed(peak, 10, 100),
            "half": needed(peak, 10, 50),
        }
    return rows


def check(root=None):
    labor = read(HERE / "labor180.json")["scenarios"]["limited_input"]
    plan = labor["plan"]
    if [plan["stations"], plan["materials"]] != read(HERE / "scarce180.json")["certificates"][
        "material_limit"
    ]:
        raise ValueError("Different factory in the Lean example")
    rows = comparison(labor)
    if rows["rush"]["post_days"] != rows["schedule"]["post_days"]:
        raise ValueError("Output differs between the rosters")
    print("10% productivity case, hours per week at peak absence", rows)
    if root is not None:
        folder = root / "capacity-180/work"
        files = read(HERE / "bottleneck-files.json")["documents"]
        count = verify(folder, files)
        if len(files) != 88 or count != 87:
            raise ValueError("Reconcile coverage of the study ledger")
        print(f"Checked the common ledger of {len(files)} files and {count} passages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    check(parser.parse_args().root)
