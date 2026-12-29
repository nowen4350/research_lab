"""A separate check one production stage down, measured in individual containers."""

import math
from fractions import Fraction as F
from itertools import pairwise

from steel_balance_census import (
    CAN_M,
    CAN_X,
    CN,
    CONS,
    FOREIGN,
    TOTAL,
    WORLD,
    panel,
)
from steel_balance_sources import pages, readings, require
from trade_forecast_data import check


def food_levels(folder):
    food = pages(folder / "food.pdf")(1)
    require(
        food,
        "CMI Food Can Shipments by Category - 1970-2025 (Billions of Cans)",
        "Human Consumption Pet Total Food",
    )
    levels = {}
    for y in range(2014, 2026):
        row = readings(food, str(y), 13, str)
        human, pet, total = (int(F(v) * 1000) for v in row[-3:])
        parts = sum(int(F(v) * 1000) for v in row[:-3] if v != "****")
        check(len([x for x in row if x == "****"]) == 5 and parts == human, "Human categories")
        levels[y] = (human + pet, total)
    return levels


def band(levels, m, x, coverage=F(1)):
    """Food-can equivalent scope only. Allow year-specific trade overlap from zero to all.

    Accept either reading of CMI levels. The sum of rounded human and pet counts
    has two rounding errors. The separately printed total has one.
    """
    combined, total = levels
    check(0 < coverage <= 1 and min(m, x) >= 0 and min(levels) > 0, "Food scope")
    lo = min(combined - 1, total - F(1, 2)) * 1_000_000 - x
    hi = max(combined + 1, total + F(1, 2)) * 1_000_000 / coverage + m
    check(lo > 0, "Exports exceed shipments")
    return F(lo), F(hi)


def change(before, after):
    return [math.floor(after[0] - before[1]), math.ceil(after[1] - before[0])]


def flat_need(base, next_year, last):
    """Lowest possible two year opening at flat use, subject to both annual deadlines."""
    need = base[0]
    early = need - next_year[1]
    total = early + need - last[1]
    opening = max(0, early, total)
    cut = max(0, early / need, total / (2 * need))
    return {"opening_at_least": int(opening), "common_cut_for_zero_pct": float(round(100 * cut, 3))}


def directions(series, y, stop):
    def imports(t, g=WORLD, codes=CAN_M):
        return sum(series[t, c, g, CONS] for c in codes)

    def report(g):
        a = [imports(y * 100 + m, g) - imports((y - 1) * 100 + m, g) for m in range(1, stop + 1)]
        return {
            "change": sum(a),
            "up": sum(x > 0 for x in a),
            "excluding_largest_gain": sum(a) - max(a),
        }

    recent = range(y * 100 + 1, y * 100 + stop + 1)
    return {
        "world": report(WORLD),
        "china": report(CN),
        "mexico": report("Mexico"),
        "mexico_0075": sum(imports(t, "Mexico", [CAN_M[-1]]) for t in recent),
        "world_0070_aerosols": sum(imports(t, WORLD, [CAN_M[-2]]) for t in recent),
        "world_under_prior_0050_family": sum(imports(t, WORLD, CAN_M[1:]) for t in recent),
    }


def containers(folder):
    data, counts = panel(folder, True)
    food = food_levels(folder)
    amounts = {}
    for y in food:

        def total(codes, o, f, y=y):
            return sum(data[y * 100 + m, c, o, f] for c in codes for m in range(1, 13))

        amounts[y] = dict(
            imports=total(CAN_M, WORLD, CONS),
            exports=total(CAN_X, WORLD, TOTAL),
            reexports=total(CAN_X, WORLD, FOREIGN),
            china=total(CAN_M, CN, CONS),
            mexico=total(CAN_M, "Mexico", CONS),
        )
    complete = {}
    for choice, cov in (("reported", F(1)), ("if_food_coverage_at_least_98_pct", F(98, 100))):
        bounds = {y: band(food[y], r["imports"], r["exports"], cov) for y, r in amounts.items()}
        yoy = {str(b): change(bounds[a], bounds[b]) for a, b in pairwise(food)}
        complete[choice] = {
            "change_range": yoy,
            "change_2021_23": change(bounds[2021], bounds[2023]),
            "declines_even_with_trade": [int(y) for y, (_, hi) in yoy.items() if hi < 0],
            "gains_even_with_trade": [int(y) for y, (lo, _) in yoy.items() if lo > 0],
            "if_2021_use_repeats": flat_need(bounds[2021], bounds[2022], bounds[2023]),
        }
    return {
        "inputs": counts,
        "trade_cans": amounts,
        "if_all_trade_in_food_flow_change": {
            str(b): (food[b][1] - food[a][1]) * 1_000_000
            + amounts[b]["imports"]
            - amounts[a]["imports"]
            - amounts[b]["exports"]
            + amounts[a]["exports"]
            for a, b in pairwise(food)
        },
        "human_plus_pet_and_reported_million": {str(y): food[y] for y in (2024, 2025)},
        "trade_stress": complete,
        "calendar_2025": directions(data, 2025, 12),
        "jan_oct_2026": directions(data, 2026, 10),
    }
