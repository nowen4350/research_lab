"""Material balances, access to stored metal and turnover of growing capital."""

import argparse
import hashlib
import json
import logging
from fractions import Fraction as Q
from pathlib import Path

from data.evidence import anchors, read

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "copper-evidence.json"
TARGET = HERE / "copper.json"


def check_sources(root, ledger, folder):
    records = read(ledger)["documents"]
    for k, v in records.items():
        path = root / folder / "work" / k
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != v["sha256"]:
                raise ValueError("Input changed: " + k)
        if v.get("checks"):
            anchors(path, v, compact=True)
    checked = sum(len(v.get("checks", [])) for v in records.values())
    if not checked:
        raise ValueError("No passage checks")
    print(f"Verified {len(records)} inputs and {checked} passages for {folder}")


def outside(refined, domestic_mine, world_secondary, elsewhere=0):
    """Minimum feed other than current domestic mines and local secondary copper."""
    if not 0 <= elsewhere <= world_secondary or min(refined, domestic_mine) < 0:
        raise ValueError("Invalid feed bridge")
    return max(0, refined - domestic_mine - (world_secondary - elsewhere))


def china():
    # Tonnes of contained copper. Treat all three numerators as separate cases.
    m = 1800000
    recycled = 5359000
    # Aurubis IFRS fiscal year ending September. Assign every tonne produced
    # in calendar 2024 to the recycled pool before counting anything from 2025.
    fy = 514000 + 582000
    prev = 130000 + 152000
    shared = fy * 45 // 100 - prev
    lower = (fy - 1000) * 445 // 1000 - (prev + 1000)
    poles = {}
    for source, r in (("industry", 13410000), ("usgs", 14000000), ("national", 14720000)):
        poles[source] = {
            "refined": r,
            "mine": m,
            "only_mine_gap": r - m,
            "outside_if_all_secondary_here": outside(r, m, recycled),
            "outside_if_us_excluded": outside(r, m, recycled, 63600),
            "outside_if_aurubis_maps": outside(r, m, recycled, lower),
            "elsewhere_needed_for_strict_half": max(0, m + recycled - r // 2 + 1),
        }
    # The 80% estimate and the sum of two rounded reported flows are alternatives.
    streams = [9540000, 2610000, 750000, 900000]
    return {
        "estimates": poles,
        "cross_calendar": [fy, prev, shared, lower],
        "ore_and_concentrates_gross": 30365000,
        "concentrate_import_content": [7000000 + 500000, streams[0] * 80 // 100],
        "estimated_feeds": streams,
        "feed_less_industry_output": sum(streams) - 13410000,
        "share_of_aurubis_lower_needed_for_usgs_ppm": (159000 * 10**6) // lower + 1,
    }


# Refined copper tonnes. Q4 survey, tables 4, 7, 8, 10, 13. Keep the rounded
# annual total, even though adding its two components gives 600 t more.
DAYS = 180
YEAR = 365
REFINERY = 889000
REPORTED = 1640000
COMEX = 453000
PLANTS = sum([3480, 13600, 12600, 7860])


def missed(gap, plant, accessible, lag, rate, days=DAYS):
    """Tonnes missed times 365 for exact arithmetic on annual rates.

    On each day the annualized service deficit is gap. Uniform post-lag deliveries
    can draw at most accessible tonnes in total at rate tonnes per day.
    """
    if min(gap, plant, accessible, lag, rate, days) < 0:
        raise ValueError("Invalid delivery schedule")
    bare = min(lag, days)
    return max(
        0,
        gap * bare - YEAR * plant,
        gap * days - YEAR * (plant + min(accessible, rate * (days - bare))),
    )


def us():
    net = 1640000 - 92600
    stock_change = 368000
    apparent = 826000 + 152000 + net - stock_change
    gap = REPORTED - REFINERY
    original = sum([4950, 12800, 12200, 7860])
    need = gap * DAYS - PLANTS * YEAR
    cases = []
    for access, lag, rate in (
        (0, 0, 0),
        (50, 0, 5000),
        (75, 0, 1800),
        (75, 0, 2500),
        (100, 18, 2100),
        (100, 19, 3000),
        (100, 30, 3000),
        (100, 60, 5000),
    ):
        scaled = missed(gap, PLANTS, COMEX * access // 100, lag, rate)
        cases.append([access, lag, rate, scaled, round(scaled / YEAR, 2)])
    return {
        "mine": 1050000,
        "ore_exports": 365000,
        "ore_imports": 126,
        "primary_refined": 826000,
        "secondary_refined": 63600,
        "total_refined": REFINERY,
        "reported_consumption": REPORTED,
        "refined_imports": 1640000,
        "refined_exports": 92600,
        "net_after_reported_stock": net - stock_change,
        "apparent_calc": apparent,
        "apparent_printed": 2150000,
        "residual": REFINERY + net - stock_change - REPORTED,
        "stocks": {
            "published": [123000, 491000],
            "plants": [original, PLANTS],
            "comex": [84700, COMEX],
            "lme_us": [525, 0],
        },
        "named_refined_imports": {"China": 20, "DRC": 187000, "Chile": 883000, "Canada": 185000},
        "annual_reported_gap": gap,
        "latest_release_day": PLANTS * YEAR // gap,
        "access_tonnes_min": -(-need // YEAR),
        "access_share_ppm": -(-need * 10**6 // (COMEX * YEAR)),
        "post_lag_rate_at_day_18": -(-need // ((DAYS - 18) * YEAR)),
        "scenario_columns": [
            "percent_access",
            "full_days_wait",
            "tonnes_per_day",
            "missed_tonnes_times_365",
            "missed_tonnes",
        ],
        "scenarios": cases,
    }


def world():
    # ICSG tables 1 & 2. Numbers below in 100 tonnes, rounded to one decimal kt.
    regions = {
        "Africa": [44759, 31109, 1934],
        "Americas": [109738, 36522, 26168],
        "Asia": [45677, 176735, 214615],
        "Europe": [23379, 36833, 38783],
        "Oceania": [8349, 4552, None],
        "World": [231903, 285751, 281500],
    }
    return {
        "columns": ["mine", "refinery", "use", "refinery_minus_mine", "use_minus_refinery"],
        "flow": {
            k: [
                100 * v if v is not None else None
                for v in (m, r, u, r - m, None if u is None else u - r)
            ]
            for k, (m, r, u) in regions.items()
        },
        "world_rounded_kt_columns": [
            "mine",
            "mine_capacity",
            "primary",
            "secondary",
            "refined",
            "refinery_capacity",
            "use",
            "balance",
            "reported_stock_change",
            "balance_adjusted_china_bonded",
        ],
        "world_rounded_kt": [23190, 28807, 23216, 5359, 28575, 35646, 28150, 425, 413, 434],
        "january_october": [[19244, 23703, 23550], [19156, 24031, 23773]],
        "october_balance_kt": [419, 104, 368],
    }


def cohort(target, factor, life, recovery=Q(1)):
    """Mass available from the single retiring cohort in a geometric path."""
    if (
        target < 0
        or factor <= 0
        or life < 1
        or not 0 <= recovery <= 1
        or any(isinstance(x, float) for x in (target, factor, recovery))
    ):
        raise ValueError("Invalid material path")
    at_most = Q(target) * recovery / (factor**life)
    return max(Q(0), target - at_most)


def scaling():
    # 100 million NEW robots per year, 8 kg each, excluding grid and compute hardware.
    tonnes = 100000000 * 8 // 1000
    rows = []
    for gross, intensity, life, recover in (
        (1, 1, 2, 1),
        (2, 1, 2, 1),
        (2, 1, 2, Q(4, 5)),
        (2, Q(7, 10), 2, 1),
        (2, Q(1, 2), 2, 1),
        (2, 1, 5, 1),
        (Q(6, 5), 1, 12, Q(9, 10)),
    ):
        needed = cohort(tonnes, gross * intensity, life, recover)
        rows.append([str(gross), str(intensity), life, str(recover), round(float(needed), 3)])
    return {
        "machines_per_year": 100000000,
        "illustrative_kg": 8,
        "tonnes": tonnes,
        "dc_2030_total_use_kt": [250, 550],
        "annual_machine_counts_matching_dc": [250000 * 1000 // 8, 550000 * 1000 // 8],
        "columns": [
            "unit_growth_factor",
            "intensity_factor",
            "life_periods",
            "recovered_fraction",
            "tonnes_outside_own_retirements",
        ],
        "paths": rows,
    }


def report():
    us_data = us()
    cn = china()
    machines = scaling()
    g = world()
    # Uncommitted headroom B, additional paid execution P, robot cohort V.
    # These are sensitivity cases, not uses to add to the dated ICSG or IEA totals.
    examples = []
    for headroom in (100000, 400000, 1000000):
        for extra in (0, 150000, 300000):
            for displacement in (0, 200000):
                gross = machines["tonnes"] - displacement
                floor = cohort(gross, 2, 2, 1)
                examples.append(
                    [
                        headroom,
                        extra,
                        displacement,
                        int(floor),
                        max(0, int(floor) + extra - headroom),
                    ]
                )
    certs = {
        "china": [1800000, 5359000, *(p["refined"] for p in cn["estimates"].values())],
        "overlap": cn["cross_calendar"],
        "us": [
            DAYS,
            REPORTED,
            REFINERY,
            PLANTS,
            COMEX,
            us_data["access_tonnes_min"],
            us_data["latest_release_day"],
            us_data["post_lag_rate_at_day_18"],
        ],
        "turnover": [
            machines["tonnes"],
            int(machines["paths"][1][4]),
            int(machines["paths"][5][4]),
        ],
        "stock": [
            *us_data["stocks"]["plants"],
            *us_data["stocks"]["comex"],
            *us_data["stocks"]["published"],
        ],
    }
    return {
        "china": cn,
        "us": us_data,
        "world": g,
        "robots": machines,
        "certificates": certs,
        "additional_columns": [
            "headroom",
            "extra_compute",
            "uniform_cohort_substitution",
            "robot_floor",
            "uncovered_tonnes",
        ],
        "additional": examples,
    }


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--root", type=Path)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", type=Path)
    opt = parser.parse_args()
    if opt.root:
        check_sources(opt.root, LEDGER, "copper-chain")
    result = report()
    if opt.write:
        opt.write.write_text(json.dumps(result, indent=2) + "\n")
    elif result != read(TARGET):
        raise ValueError("Recheck the copper assumptions and quantities")
    print(result["certificates"])
