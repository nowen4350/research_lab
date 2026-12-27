"""How much line time can the buyer spend on one extra multi-pick?"""

import argparse
import json
import logging
import re
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path

from bottleneck_data import HERE, verify

from data.evidence import read

LEDGER = HERE / "robotics-files.json"
RESULTS = HERE / "robotics.json"
JOBS = 1_000_000
CYCLES_PER_HOUR = 1_000
PER_BP = JOBS // 10_000


@dataclass(frozen=True)
class Events:
    misses: int
    multiple: int

    def __post_init__(self):
        if not (0 <= self.misses <= JOBS and 0 <= self.multiple <= JOBS):
            raise ValueError("Event counts outside the lot")

    def hours(self, miss, multi, dispatch=None):
        """Additional blocked cycles per event. Dispatch runs concurrently with a buffer."""
        if min(miss, multi) < 0 or (dispatch is not None and dispatch <= 0):
            raise ValueError("Check lost cycles and dispatch rate")
        cycles = JOBS + self.misses * miss + self.multiple * multi
        hours = Fraction(cycles, CYCLES_PER_HOUR)
        return hours if dispatch is None else max(hours, Fraction(JOBS, dispatch))


def row(document, page, label):
    """Use the same published table cells that the archive replay checks on the page."""
    (cells,) = (
        check["text"].replace(",", "").split()[1:]
        for check in document["checks"]
        if check["page"] == page and check["text"].startswith(label + " ")
    )
    return cells


def workcell(document, label):
    if {"page": 6, "text": "1M inducts per treatment group"} not in document["checks"]:
        raise ValueError("Missing Table 2 denominator")
    misses, percent = row(document, 6, label)
    _, _, _, multiple = row(document, 7, label)
    if f"{100 * int(misses) / JOBS:.2f}%" != percent:
        raise ValueError("Miss rate disagrees with count")
    # Table 3 prints two decimal places in percent, hence whole basis points.
    if not re.fullmatch(r"\d+\.\d\d%", multiple):
        raise ValueError("Revisit multi-pick rate precision")
    bp = int(multiple[:-1].replace(".", ""))
    return Events(int(misses), bp * PER_BP)


def failure_rate(document, label):
    total, failed, success = row(document, 9, label)
    rate = Fraction(int(failed), int(total))
    if not 0 <= rate <= 1 or f"{float(100 * (1 - rate)):.2f}%" != success:
        raise ValueError("Fleet success rate disagrees with counts")
    return rate


def rounded(value):
    return float(round(value, 6))


def comparison(control, treatment, miss, multi, dispatch=None):
    before = control.hours(miss, multi, dispatch)
    after = treatment.hours(miss, multi, dispatch)
    return {
        "control_per_hour": rounded(JOBS / before),
        "treatment_per_hour": rounded(JOBS / after),
        "hours_saved": rounded(before - after),
    }


def results(documents):
    fleet = documents["robin.pdf"]
    change = failure_rate(fleet, "TopoZ-Center") - failure_rate(fleet, "LPR-Center")
    control, treatment = (workcell(documents["picks.pdf"], arm) for arm in ("C", "T"))
    fewer = control.misses - treatment.misses
    extra = treatment.multiple - control.multiple
    # Half a basis point on each arm. Include both endpoints conservatively.
    if fewer <= 0 or extra <= PER_BP:
        raise ValueError("Revisit the direction of the tradeoff")
    half = PER_BP // 2
    costs = {}
    for name, miss, multi in (
        ("slow_separation", 1, 12),
        ("fast_separation", 1, 6),
        ("fast_separation_and_retry", Fraction(1, 2), 6),
    ):
        bounds = []
        for error in (-half, half):
            c = replace(control, multiple=control.multiple + error)
            t = replace(treatment, multiple=treatment.multiple - error)
            bounds.append(rounded(c.hours(miss, multi) - t.hours(miss, multi)))
        costs[name] = {
            "cycles_per_miss": rounded(miss),
            "cycles_per_multiple_pick": multi,
            **comparison(control, treatment, miss, multi),
            "hours_saved_rounding_bounds": bounds,
        }
    # Unbuffered serial delay between decisions. Convert each lost cycle to
    # microseconds, spreading the net change over all initial attempts.
    delay = [
        Fraction((fewer - 6 * d) * 3_600_000_000, CYCLES_PER_HOUR * JOBS)
        for d in (extra + PER_BP, extra, extra - PER_BP)
    ]
    return {
        "fleet_failure_drop_pp": rounded(100 * change),
        "workcell": {
            "misses_avoided": fewer,
            "relative_miss_drop_pct": rounded(Fraction(100 * fewer, control.misses)),
            "extra_multi_at_printed_rates": extra,
            "extra_multi_bounds": [extra - PER_BP, extra + PER_BP],
        },
        "scenario": {
            "tie_delay_ratio": rounded(Fraction(fewer, extra)),
            "serial_delay_us": [rounded(v) for v in delay],
            "recovery_cycles": costs,
            "six_with_dispatch_900": comparison(control, treatment, 1, 6, 900),
            "instant_recovery": comparison(control, treatment, 0, 0),
        },
    }


def check(root=None):
    documents = read(LEDGER)["documents"]
    if len(documents) != 7 or any(not d["checks"] for d in documents.values()):
        raise ValueError("Incomplete robotics ledger")
    if root is not None:
        count = verify(root / "robot-line/work", documents)
        print(f"Verified {len(documents)} records including one excerpt and {count} passages.")
    if results(documents) != read(RESULTS):
        raise ValueError("Robot comparison changed. Review sources and assumptions.")
    print("Verified two fleet arms, two test arms, five scenarios and three rounding intervals.")


if __name__ == "__main__":
    # The BMW release emits font and object warnings. Verify the bytes and every passage.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="recompute from Git")
    mode.add_argument("--root", type=Path, help="also check the archived sources")
    mode.add_argument("--print", action="store_true", help="print recomputed results")
    args = parser.parse_args()
    if args.print:
        print(json.dumps(results(read(LEDGER)["documents"]), indent=2))
    else:
        check(args.root)
