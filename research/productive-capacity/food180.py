"""Fixed-output food cost comparisons. Replay from saved aggregates or local archives."""

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

from bottleneck_data import ACCOUNTS, HERE, LOCK, food, verify
from openpyxl import load_workbook
from scarcity import food_cost, meals

from data.collections.inputs import SHEETS
from data.collections.release import check_file, paths
from data.evidence import read

RESULTS = HERE / "food180.json"
DOCUMENTS = ("ers.zip", "ers25.xlsx", "ers.html", "apples.html", "grocery.pdf", "sigala.json")
FARM = ("Crops", "Livestock", "Forestry, fishing, and agricultural services")
FRESH = ("Fresh fruits", "Fresh vegetables")


def spending(folder):
    """Use dollar levels for weighting, before ERS rounds cents per dollar."""
    totals = {}
    with ZipFile(folder / "ers.zip") as archive, archive.open("food-dollar-nominal.csv") as raw:
        for d in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")):
            name = d["AccountName"]
            if name not in ("Food", "Food at home", *FRESH):
                continue
            if (d["Year"], d["Type"], d["Unit"]) != ("2025", "Food", "Million U.S. dollars"):
                continue
            key = (name, d["Series"], d["CategoryName"], d["ValueTypeDesc"])
            if key in totals:
                raise ValueError("Duplicate dollar amount")
            totals[key] = float(d["Value"])

    def pay(account, industry):
        return totals[account, "Industry group by primary factor", industry, "Salary and benefits"]

    return {
        "domestic": {
            k: totals[k, "Total spending by production source", "Domestic food dollars", "Total"]
            for k in ("Food", "Food at home", *FRESH)
        },
        "farm_pay": round(sum(pay("Food", k) for k in FARM), 1),
        "processing_pay": pay("Food", "Food processing"),
        "fresh_retail_pay": round(sum(pay(k, "Food retail") for k in FRESH), 1),
    }


def producer_rows(folder):
    """The shared benchmark omits factor rows. Use its exact workbook and industry axis."""
    lock = read(LOCK)
    path = paths(folder, lock)["bea"]
    check_file(path, lock["sources"]["bea"])
    member, header = SHEETS["purchases"]
    with ZipFile(path) as z:
        book = load_workbook(io.BytesIO(z.read(member)), read_only=True, data_only=True)
    try:
        rows = list(book["2017"].values)
    finally:
        book.close()
    ids = list(map(str, rows[header][2:404]))
    if len(set(ids)) != 402 or rows[1][0] != "[Millions of dollars]":
        raise ValueError("Check BEA industry axis and units")
    fields = ("V00100", "T005", "T018", "VABAS")
    factors = [r for r in rows if r[0] in fields]
    if len(factors) != len(fields) or {r[0] for r in factors} != set(fields):
        raise ValueError("Missing or repeated BEA factor")
    by_code = {r[0]: r for r in factors}
    result = {}
    for i, code in enumerate(ids, 2):
        if code.startswith(("111", "112", "311")) and not code.startswith("3111"):
            pay, inputs, output, added = (by_code[k][i] for k in fields)
            if abs(output - inputs - added) > 1:
                raise ValueError(f"Unbalanced industry {code}")
            result[code] = [pay, inputs, output]
    return result


def sources(root):
    folder = root / "capacity-180/work"
    ledger = read(HERE / "bottleneck-files.json")["documents"]
    count = verify(folder, {k: ledger[k] for k in DOCUMENTS})
    bea = producer_rows(root / "collections")
    print(f"Checked {len(DOCUMENTS)} files, {count} passages and the BEA archive.", file=sys.stderr)
    return {
        "ers_2025_cents": food(folder),
        "ers_2025_million_usd": spending(folder),
        "bea_2017_pay_inputs_output_million_usd": bea,
    }


def producer_cases(rows):
    """Cents per original dollar of gross output. Compare two separate interventions."""
    if len(rows) != 32:
        raise ValueError("Expected 32 BEA industries")
    results = {}
    for name, prefix, n in (("farms", ("111", "112"), 10), ("processing", ("311",), 22)):
        group = [r for k, r in rows.items() if k.startswith(prefix) and not k.startswith("3111")]
        if len(group) != n or any(min(p, m, y - m - p) <= 0 for p, m, y in group):
            raise ValueError(f"Check {name} coverage and units")
        pay, inputs, output = map(sum, zip(*group, strict=True))
        results[name] = {
            "industries": len(group),
            "pay_cut_5_cents": round(5 * pay / output, 4),
            "input_cut_1_cents": round(inputs / output, 4),
            "input_cut_wins": sum(m > 5 * p for p, m, _ in group),
            "pay_pct_to_match_input_cut": round(inputs / pay, 4),
        }
    return results


def basket(dollars):
    domestic = dollars["domestic"]
    home = domestic["Food at home"]
    fresh = sum(domestic[k] for k in FRESH)
    if not 0 < dollars["fresh_retail_pay"] < fresh < home < domestic["Food"]:
        raise ValueError("Invalid domestic spending weights")
    share = fresh / home
    # Scope both the waste opportunity and the fee to the two fresh accounts.
    retail = 100 * dollars["fresh_retail_pay"] / fresh
    return {
        "national_farm_5_cents": round(5 * dollars["farm_pay"] / domestic["Food"], 4),
        "national_processing_5_cents": round(5 * dollars["processing_pay"] / domestic["Food"], 4),
        "national_both_5_cents": round(
            5 * (dollars["farm_pay"] + dollars["processing_pay"]) / domestic["Food"], 4
        ),
        "fresh_share_home_pct": round(100 * share, 4),
        "fresh_waste_gross_home_cents": round(share * 3 * 0.148, 5),
        "fresh_combined_home_cents": round(share * (retail * 0.05 + 3 * 0.148 - 0.5), 5),
    }


def waste_test(pay, rate):
    """One kg discarded per $100 of sales. Only avoidable purchases count."""
    if not 0 < rate <= 50 or pay <= 0:
        raise ValueError("The avoided mass must fit in either half of the basket")
    # Two half-kg lots at $1 and $5 per kg. Reduction can come from either lot.
    # Convert the mass reduction to percent of the original $3 discard bill.
    fraction = rate / 100
    pay_cut = (1 + 0.5 - 3 * fraction) / pay
    # A 10% gain in output per hour releases 1/11 of covered hours at fixed volume.
    # Only count the part that can actually be removed from payroll.
    return {
        "low_value_net": food_cost(pay, 0, 3, rate / 3, 0.5, 0)["net"],
        "high_value_net": food_cost(pay, 0, 3, 5 * rate / 3, 0.5, 0)["net"],
        "break_even_usd_per_kg": round(0.5 / fraction, 4),
        "pay_pct_for_one_cent_net_at_mean_value": round(100 * pay_cut, 4),
        "coverage_pct_at_10pct_productivity_gain": round(1100 * pay_cut, 4),
        # A flat daily opportunity and a prepaid 180-day contract. Require strict gain.
        "min_live_days_waste_only_at_mean_value": next(
            (days for days in range(1, 181) if 3 * rate * days > 50 * 180), None
        ),
    }


def results(inputs):
    accounts = inputs["ers_2025_cents"]
    if set(accounts) != set(ACCOUNTS):
        raise ValueError("Check the three ERS accounts")
    scales = {}
    for account, record in accounts.items():
        pay = record["pay_by_industry"]
        if len(pay) != 13 or abs(sum(pay.values()) - record["all_pay"]) > 0.4:
            raise ValueError("Check the salary and benefit totals")
        scales[account] = {
            "farm_pay": round(sum(pay[k] for k in FARM), 1),
            "processing_pay": pay["Food processing"],
            "services_pay": pay["Food services"],
            "retail_pay": pay["Food retail"],
        }
    counter = scales["Food at limited-service restaurants"]["services_pay"]
    return {
        "inputs": inputs,
        "producer": producer_cases(inputs["bea_2017_pay_inputs_output_million_usd"]),
        "domestic": basket(inputs["ers_2025_million_usd"]),
        "pay_cents": scales,
        "meals": meals(accounts),
        "waste": {
            "counter": waste_test(counter, 30),
            "home": waste_test(scales["Food at home"]["retail_pay"], 14.8),
        },
    }


def check(root=None):
    saved = read(RESULTS)
    actual = results(saved["inputs"] if root is None else sources(root))
    if actual != saved:
        raise ValueError("Food results changed. Inspect the inputs and recompute.")
    if root is not None:
        print("Matched 231 ERS cells across CSV and workbook and rebuilt producer costs.")
    print("Verified 32 industries, 3 accounts, 8 meal cases and 2 waste comparisons.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="use the public aggregates")
    mode.add_argument("--root", type=Path, help="verify against the private archive")
    mode.add_argument("--rebuild", type=Path, help="print new results from the private archive")
    args = parser.parse_args()
    if args.rebuild:
        print(json.dumps(results(sources(args.rebuild)), indent=2, allow_nan=False))
    else:
        check(args.root)
