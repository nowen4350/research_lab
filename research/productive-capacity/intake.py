"""Claims handling, case selection and the price of a whole book of work."""

import argparse
import json
import os
import re
import sys
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "intake-files.json"
YEARS = (2023, 2024, 2025)
HALF_TENTH = Fraction(1, 20)


def rows(documents):
    """Use the same short numeric rows for the Git replay and the PDF checks."""
    cells = {}
    for name, doc in documents.items():
        if not doc["checks"]:
            raise ValueError(f"No probes for {name}")
        for check in doc["checks"]:
            if "key" in check:
                key = check["key"]
                numbers = re.findall(r"\d+(?:\.\d+)?", check["text"].replace(",", ""))
                if not numbers or key in cells:
                    raise ValueError(f"Empty or duplicate row {key}")
                cells[key] = tuple(map(Fraction, numbers))
    if any(cells[k] != cells[k + "_cn"] for k in ("cases", "automatic")):
        raise ValueError("Recheck the Chinese and English operating tables")
    return cells


def share(cells, key):
    (pct,) = cells[key]
    if not 0 < pct < 100:
        raise ValueError(f"Invalid percentage for {key}")
    return pct / 100


def nova(cells):
    """Annual counts in cases. Financial rows alternate RMB thousands and percentages."""
    own, manual, external, peak = (
        share(cells, key) for key in ("own", "own_manual", "external", "peak")
    )
    if own + external != 1 or own - manual != cells["automatic"][-1] / 100:
        raise ValueError("Independent handling does not reconcile with the three routes")

    annual = {}
    revenue, profit = cells["review_revenue"], cells["review_gross_profit"]
    if len(revenue) != 6 or len(profit) != 6:
        raise ValueError("Expected three amount and percentage pairs per financial row")
    for year, millions, pct, sales, gross, margin in zip(
        YEARS,
        cells["cases"],
        cells["automatic"],
        revenue[::2],
        profit[::2],
        profit[1::2],
        strict=True,
    ):
        if not (millions > 0 and 0 < pct < 100 and 0 < gross < sales):
            raise ValueError("Invalid case or service figures")
        if abs(100 * gross / sales - margin) > HALF_TENTH:
            raise ValueError("Gross profit misses the reported margin")
        cases = millions * 1_000_000
        annual[year] = {
            "automatic": cases * pct / 100,
            "other": cases * (100 - pct) / 100,
            "service_cost_rmb": (sales - gross) * 1000,
            "cost_per_review_index_rmb": (sales - gross) * 1000 / cases,
        }

    old_volume, volume = (n * 1_000_000 for n in cells["cases"][1:])
    base, end = annual[2024], annual[2025]
    prev_cost = base["cost_per_review_index_rmb"]
    (acquired_revenue,) = cells["tianxin"]
    # Stress allocations are illustrative. Neither acquisition costs nor counts are isolated.
    assumed_cost = 40_000_000
    if not 0 < assumed_cost < acquired_revenue or volume <= 1_000_000:
        raise ValueError("Revisit acquisition examples")
    return {
        "annual": annual,
        "own_manual_2025": volume * manual,
        "third_party_2025": volume * external,
        "excess_if_using_peak": volume * peak - end["automatic"],
        "fewer_other_at_2024_volume": base["other"] - old_volume * (manual + external),
        "more_other_from_growth": (volume - old_volume) * (manual + external),
        "extra_other_minutes_to_erase_decline_pct": 100 * (base["other"] / end["other"] - 1),
        "cost_per_review_index_change_pct": 100
        * (end["cost_per_review_index_rmb"] / prev_cost - 1),
        "cost_to_remove_for_parity_at_zero_acquired_cases": end["service_cost_rmb"]
        - prev_cost * volume,
        "acquisition_stress_rmb_per_review": {
            n: (end["service_cost_rmb"] - assumed_cost) / (volume - n) for n in (200_000, 1_000_000)
        },
        "za_selected_purchases_vs_provider_sales_rmb": {
            year: [1000 * (fees + goods), 1000 * billed]
            for year, fees, goods, billed in zip(
                (2024, 2025),
                reversed(cells["za_fees"]),
                reversed(cells["za_goods"]),
                cells["za_sales"][1:],
                strict=True,
            )
        },
    }


def rounding(cells):
    """Enclose changes under half a last printed unit on each side, not sampling error."""
    old, new = cells["cases"][1:]
    prev, now = (100 - pct for pct in cells["automatic"][1:])
    (growth,) = cells["growth"]
    d = HALF_TENTH
    if not (old > d and new > d and prev > d and now > d):
        raise ValueError("Positive endpoints required")
    # Moving all four inputs to the appropriate corners attains the extrema.
    changes, with_growth, unit_cost = [], [], []
    revenue, profit = cells["review_revenue"], cells["review_gross_profit"]
    cost24, cost25 = (revenue[i] - profit[i] for i in (2, 4))
    for offset in (-d, d):
        changes.append(
            10_000 * ((new + offset) * (now + offset) - (old - offset) * (prev - offset))
        )
        growth_ratio = (100 + growth + offset) / 100
        if not (new - d) / (old + d) <= growth_ratio <= (new + d) / (old - d):
            raise ValueError("Recheck growth against annual volumes")
        with_growth.append(100 * (growth_ratio * (now + offset) / (prev - offset) - 1))
        unit_cost.append(100 * (cost25 * (old + offset) / (cost24 * (new - offset)) - 1))
    return {
        "change_in_other_cases": changes,
        "if_growth_measured_separately_change_pct": with_growth,
        "volume_rounding_only_cost_index_change_pct": unit_cost,
    }


def quarters(cells):
    """Join overlapping supplements. Check all matching Q3 values against separate tables."""
    premiums, rates = {}, {}
    for year in (24, 25, 26):
        for series, name, length in ((premiums, "gep", 9), (rates, "lae", 5)):
            end = 4 * year + 3
            for q, value in zip(
                range(end - length + 1, end + 1), cells[f"{name}_{year}_letter"], strict=True
            ):
                if value <= 0 or series.setdefault(q, value) != value:
                    raise ValueError(f"Inconsistent {name} for quarter {q}")
    (first,), (second, prior), (fourth, third) = cells["gep22"], cells["gep23"], cells["gep25"]
    if first != prior:
        raise ValueError("Q3 2022 premium changed")
    for year, gep, rate in zip(
        range(22, 26), (first, second, third, fourth), cells["lae"], strict=True
    ):
        q = 4 * year + 3
        if premiums[q] != gep or rates.setdefault(q, rate) != rate:
            raise ValueError("Q3 disagreement between operating metrics, chart and supplements")
    return [(premiums[q], rates[q]) for q in sorted(rates)]


def expense_band(series, radius=Fraction(1, 2)):
    """Intersect allowable USD millions. Reversed endpoints rule out any constant."""
    if not series or radius < 0:
        raise ValueError("Need observations and nonnegative rounding tolerance")
    return [
        max((g - HALF_TENTH) * (p - radius) / 100 for g, p in series),
        min((g + HALF_TENTH) * (p + radius) / 100 for g, p in series),
    ]


def lemonade(cells):
    """Keep accident-year reports separate from as-of automation and quarterly expense."""
    intake, complete = (share(cells, k) for k in ("first_notice", "start_finish"))
    counts = {
        year: sum(cells[line + year][-1] for line in ("home", "pet", "car"))
        for year in ("22", "25")
    }
    pet = cells["pet25"][-1] / counts["25"]
    if not complete <= intake or not 0 < pet < 1:
        raise ValueError("Recheck claim rates and case mix")
    series = quarters(cells)
    # One isolated quarter, then thirteen consecutive observations from 2023 Q3.
    thirds = [series[0], *series[1::4]]
    (then, old), (now, new) = thirds[0], thirds[-2]
    (floor,) = cells["volume_floor"]
    if min(then, now, floor, old, new) <= 0:
        raise ValueError("Positive premiums, ratios and claim growth factor required")

    # GEP in millions to a tenth, chart percentages to whole points.
    def expense_ratio(direction):
        rate_error, gep_error = Fraction(direction, 2), direction * HALF_TENTH
        return (new + rate_error) * (now + gep_error) / ((old - rate_error) * (then - gep_error))

    return {
        "reported_occurrences": counts,
        "accident_year_factor": counts["25"] / counts["22"],
        "pet_pct": 100 * pet,
        "pet_rate_if_all_automation_is_pet_pct": 100 * complete / pet,
        "automated_notices_minus_full_per_10000": 10_000 * (intake - complete),
        "q3_2022_to_2026_implied_lae_usd_millions": [g * p / 100 for g, p in thirds],
        "q3_rates_at_constant_18_3m": [1830 / g for g, _ in thirds],
        "q3_constant_band": expense_band(thirds),
        "all_13_quarters_max_floor_min_ceiling": expense_band(series[1:]),
        "all_13_quarters_one_point": expense_band(series[1:], 1),
        "minimum_q3_to_q4_2023_fall_usd": 1_000_000
        * (expense_band([series[1]])[0] - expense_band([series[2]])[1]),
        "implied_q3_2022_to_2025_change_pct": [100 * (expense_ratio(i) - 1) for i in (-1, 0, 1)],
        "per_claim_decline_lower_pct_if_same_volume_basis": 100 * (1 - expense_ratio(1) / floor),
    }


def lot(total, long, automated, automated_long, *, overhead=Fraction(1, 10)):
    """Cost in old short-case units. One long desk file takes four times as much work."""
    if any(type(n) is not int or n < 0 for n in (total, long, automated, automated_long)):
        raise ValueError("Nonnegative whole cases required")
    if (
        not total
        or overhead < 0
        or not (automated_long <= long <= total and 0 <= automated - automated_long <= total - long)
    ):
        raise ValueError("Impossible allocation")
    before = total + 3 * long
    replaced = automated + 3 * automated_long
    after = before - replaced + Fraction(replaced, 1000) + total * overhead
    return {
        "work_displaced": replaced,
        "cost": after,
        "saving_pct": 100 * (1 - after / before),
    }


def comparison(cells):
    """Compare two routes on identical files, without pooling the issuer cohorts."""
    low, high = 10_000 * share(cells, "start_finish"), 100 * cells["automatic"][-1]
    if not (low.is_integer() and high.is_integer() and 0 < low < high <= 8000):
        raise ValueError("Revisit the common workload")
    low, high = int(low), int(high)
    flip = (high - low) // 3 + 1
    lower = lot(10_000, 2000, low, 0)
    higher = lot(10_000, 2000, high, 0)

    # The same shock from an already automated baseline, with no new eligible files.
    def incremental(n):
        processor = Fraction(n, 10)
        unchanged = 16_000 - n + 1000
        return 100 * (processor - processor / 1000) / (unchanged + processor)

    return {
        "short_first": {low: lower, high: higher},
        "higher_route_extra_fee_per_file_to_tie": (lower["cost"] - higher["cost"]) / 10_000,
        "already_automated_saving_pct": {n: incremental(n) for n in (low, high)},
        "all_short_and_long_eligible": lot(10_000, 2000, 10_000, 2000),
        "low_route_long_cases_to_win": flip,
        "low_route_after_switch": lot(10_000, 2000, low, flip),
        "higher_route_contribution_at_binding_price": {
            "legacy": 16_000 - higher["cost"],
            "lower_quote": lower["cost"] - higher["cost"],
            "equal_cost": 0,
        },
    }


def occupation(data):
    """Two marginal task relevance percentages for the same US occupation."""
    forms, followup = data["rows"]
    if [forms[0], followup[0]] != [23313, 23317]:
        raise ValueError("Recheck forms and missing-information task IDs")
    for _, value, n, lo, hi in data["rows"]:
        if n <= 0 or not 0 <= lo <= value <= hi <= 100:
            raise ValueError("Invalid O*NET task rating")
    a, b = (Fraction(str(row[1])) for row in (forms, followup))
    return [max(0, a + b - 100), min(a, b)]


def results(ledger):
    cells = rows(ledger["documents"])
    return {
        "nova": nova(cells),
        "rounding": rounding(cells),
        "lemonade": lemonade(cells),
        "clerks_overlap_pct_if_common_population": occupation(ledger["reused"]["onet.zip"]),
        "common_book": comparison(cells),
    }


def verify_archive(root, ledger):
    """Reuse the lab's digest, PDF and O*NET readers. The Git-only run is standard library."""
    from bottleneck_data import read_table, verify

    from data.evidence import read

    path = root / ledger["directory"]
    docs = ledger["documents"]
    spec = ledger["reused"]["onet.zip"]
    onet = read(HERE / spec["ledger"])["documents"]["onet.zip"]
    release = read(HERE.parents[1] / "releases" / (spec["release"] + ".json"))
    if release["files"].get(spec["original_path"]) != onet["sha256"]:
        raise ValueError("O*NET does not match the named release")
    if len(docs) != 11 or spec["table"] != "db_31_1_csv/task_ratings.csv":
        raise ValueError("Recheck archive coverage")
    probes = verify(path, {**docs, "onet.zip": onet})
    observed = []
    with ZipFile(path / "onet.zip") as archive:
        for row in read_table(archive, "task_ratings"):
            if (
                row["O*NET-SOC Code"] == spec["occupation"]
                and row["Scale ID"] == spec["scale"]
                and int(row["Task ID"]) in {23313, 23317}
            ):
                if (row["Date"], row["Domain Source"], row["Recommend Suppress"]) != (
                    spec["date"],
                    "Incumbent",
                    "N",
                ):
                    raise ValueError("Different or suppressed occupation data")
                observed.append(
                    [
                        int(row["Task ID"]),
                        float(row["Data Value"]),
                        int(row["N"]),
                        float(row["Lower CI Bound"]),
                        float(row["Upper CI Bound"]),
                    ]
                )
    if sorted(observed) != spec["rows"]:
        raise ValueError("O*NET tasks changed")
    return f"{len(docs) + 1} files, {probes} PDF probes, {len(observed)} task ratings"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="calculate from the public ledger")
    mode.add_argument("--root", type=Path, help="also check the private archive offline")
    args = parser.parse_args()
    if args.root is not None and find_spec("cryptography") is None:
        # As for Adobe, some issuer PDFs require pypdf's optional reader.
        os.execvp(
            "uv",
            [
                "uv",
                "run",
                "--locked",
                "--offline",
                "--with",
                "cryptography==51.0.1",
                "python",
                *sys.argv,
            ],
        )
    ledger = json.loads(LEDGER.read_text())
    output = results(ledger)
    if args.root is not None:
        sys.path.insert(0, str(HERE.parents[1]))  # Shared evidence readers live at the repo root.
        print("Verified", verify_archive(args.root, ledger), file=sys.stderr)
    print(json.dumps(output, indent=2, default=lambda v: round(float(v), 6)))


if __name__ == "__main__":
    main()
