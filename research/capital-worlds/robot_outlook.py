"""Compare dated forecasts and solve the separate ten-year procurement experiment."""

import argparse
import json
import logging
import re
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from bipeds import PEAK, live, ramp
from robot_game import Rules, solve, vendor

from data.evidence import anchors, archived, read
from research.leverage.forecast_scores import loss

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "robot-vintages.json"
RESULT = HERE / "robot-outlook.json"
LEAN = HERE.parents[1] / "proofs/Studies/Humanoids.lean"
CASES = ("base", "bear", "bull", "blue")


def audit(ship, stock):
    """Robust lower bound with +/- 500 units per printed cell, even decimal cells."""
    if len(ship) != 13 or len(stock) != 13 or min(*ship, *stock) < 1000:
        raise ValueError("Need 2023–35 positive levels in units")
    growth = min(100 * (ship[i + 1] - 500) // (ship[i] + 500) for i in range(3, 12))
    covered = stock[-2] - stock[2] - 1000
    upper = stock[-1] + 500
    gap = growth * covered // 100 - upper
    lag = [stock[i] - stock[i - 1] - ship[i] + stock[i - 5] for i in range(5, 13)]
    final_five = sum(ship[-5:])
    # This separate experiment grants a single buyer all shipments in the chosen years.
    path = ramp(ship[7], [min(x, PEAK) for x in ship[8:]] + [PEAK] * 5)
    return {
        "annual_2030": ship[7],
        "annual_2035": ship[-1],
        "stock_2035": stock[-1],
        "last_five": final_five,
        "fixed_life_gap": final_five - stock[-1],
        "lag_max_abs": max(map(abs, lag)),
        "lag_exact": lag.count(0),
        "growth_percent_of_previous": growth,
        "covered_min": covered,
        "next_max": upper,
        "deficit": gap,
        "surviving_2040": live(path, 10),
    }


def exhibit(data):
    if data["start"] != 2023 or set(data["thousands"]) != set(CASES):
        raise ValueError("Changed display")
    rows = {}
    for name, (x, s) in data["thousands"].items():
        rows[name] = audit([round(a * 1000) for a in x], [round(a * 1000) for a in s])
    return {
        "paths": rows,
        "previous_2025": 1000 * data["prior_2025"],
        "new_2025": 1000 * data["thousands"]["base"][0][2],
    }


def check_bridge(rows):
    # Theorem inputs are derived floors and bounds, not a claim of source correctness.
    calls = re.findall(
        r"theorem (\w+) .*?Fits \((\d+) / 100\) (\d+) (\d+) extra\) :\s+(\d+) ≤ extra",
        LEAN.read_text(),
    )
    expected = [
        (
            name,
            *(
                str(rows[name][k])
                for k in ("growth_percent_of_previous", "covered_min", "next_max", "deficit")
            ),
        )
        for name in CASES
    ]
    if calls != expected:
        raise ValueError("Check Lean hypotheses against the table")


def revisions(docs, bank):
    old = docs["ms24.html"]["us_working"]["2050"]
    new = docs["outlook.html"]["us_in_use"]["2050"]
    scale = docs["lens.pdf"]["world_adoption"]["2030"]
    estimate = docs["omdia.txt"]["world_shipments_2025_approx"]
    return {
        "ms_us_2050_change": new - old,
        "ms_us_2050_relative": str(F(new - old, old)),
        "ms_if_world_2030_bounds_seed": sum(ramp(scale, [PEAK] * 10)),
        "goldman_2025_against_proxy": {
            k: {
                metric: round(loss(metric, bank[k], estimate), 6)
                for metric in ("absolute", "abs_log")
            }
            for k in ("previous_2025", "new_2025")
        },
    }


def pair(seed, renewal, **kwargs):
    (private, policy), (public, _) = [
        solve(Rules(show, renewal, **kwargs), seed) for show in (False, True)
    ]
    return public.buyer - private.buyer, private, public, policy


def market(seed):
    values = {}
    for prob in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
        gain, private, public, policy = pair(seed, prob)
        values[str(prob)] = {
            "states": len(policy),
            "value": float(gain),
            "private_mean_m": float(private.fleet),
            "public_mean_m": float(public.fleet),
            "private_hit": float(private.hit),
            "public_hit": float(public.hit),
            "private_first_bid": float(policy[10, seed, 0][0].price),
        }
    rotating, returning = (F(values[q]["value"]) for q in ("0", "1"))
    fee, revenue = vendor(rotating, returning)
    return {
        "renewal": values,
        "fee": float(fee),
        "seller_revenue": float(revenue),
        "adopters": [q for q in ("0", "1") if values[q]["value"] >= fee],
    }


def sensitivity():
    # In this finite set the inequalities are strict at an interior illustrative fee.
    bounds = []
    for ticks, accept, prefer in product((1, 2, 4, 16), (False, True), (False, True)):
        a, b, c, d = [
            pair(seed, r, ticks=ticks, accept_equal=accept, prefer_trade=prefer)[0]
            for seed, r in product((2, 3), (0, 1))
        ]
        bounds.append((max(b, c), min(a, d)))
    return {
        "settings": len(bounds),
        "above": float(max(lo for lo, _ in bounds)),
        "below": float(min(hi for _, hi in bounds)),
        "at_fee_4": sum(lo < 4 < hi for lo, hi in bounds),
        "no_bonus_hit": [float(pair(2, r, bonus=0)[1].hit) for r in (0, 1)],
    }


def build(bank, docs):
    check_bridge(bank["paths"])
    return {
        "goldman": bank,
        "revisions": revisions(docs, bank),
        "game": {str(seed): market(seed) for seed in (2, 3, 4)},
        "sensitivity": sensitivity(),
    }


def verify(root, docs):
    if not docs:
        raise ValueError("No documents")
    folder = root / "nested/v1"
    for name, record in docs.items():
        path = archived(folder, Path(name).stem, record)
        anchors(path, record)
    print(len(docs), "records,", sum(len(r["checks"]) for r in docs.values()), "anchors")
    return exhibit(read(folder / "exhibit.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write and args.root is None:
        parser.error("--write needs the original archive")
    docs = read(SOURCES)["documents"]
    bank = verify(args.root, docs) if args.root else read(RESULT)["goldman"]
    output = build(bank, docs)
    if args.write:
        RESULT.write_text(json.dumps(output, indent=2) + "\n")
    if output != read(RESULT):
        raise ValueError("Forecast audit or equilibrium changed")
    print("4 scenarios, 4 theorem inputs, 3 starting levels, 16 price and tie settings")


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    main()
