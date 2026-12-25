"""Exploratory seasonal checks for gas deliveries. No causal normalization."""

import csv
import gzip
from collections import Counter
from statistics import mean

from disruption import QUARTERS, gas_table, months

GROUPS = {"shoulder": (4, 10), "mild": (5, 9), "summer": (6, 7, 8)}


def weather(root):
    with (root / "temp.csv").open(encoding="utf-8") as f:
        rows = csv.DictReader(s for s in f if not s.startswith("#"))
        temp = {r["month"][:7]: float(r["2t"]) for r in rows}
    with gzip.open(root / "weather.tsv.gz", "rt", encoding="utf-8-sig") as f:
        table = csv.reader(f, delimiter="\t")
        _, *dates = next(table)
        hdd = {}
        for key, *values in table:
            if key == "M,NR,HDD,EU27_2020":
                hdd = {
                    k.strip(): float(v.split()[0])
                    for k, v in zip(dates, values, strict=True)
                    if not v.strip().startswith(":")
                }
    if max(hdd) != "2025-12" or max(temp) != "2026-10":
        raise ValueError("Check data releases")
    return temp, hdd


def slope(x, y):
    denom = sum(v * v for v in x)
    if not denom:
        raise ValueError("No temperature variation")
    return sum(a * b for a, b in zip(x, y, strict=True)) / denom


def pairs(sd, years, which):
    return [sd[y, m] for y in years for m in which]


def monthly(series, end, start=2014):
    return {
        (y, m): series[f"{y}-{m:02d}"] - series[f"{y - 1}-{m:02d}"]
        for y in range(start, end + 1)
        for m in range(4, 11)
    }


def score(x, target, which):
    def calc(last):
        return slope(
            pairs(x, range(2014, last + 1), which), pairs(target, range(2014, last + 1), which)
        )

    error = []
    flat = []
    for year in range(2020, 2026):
        beta = calc(year - 1)
        for m in which:
            flat.append(abs(target[year, m]))
            error.append(abs(target[year, m] - beta * x[year, m]))
    return {
        "tests": len(error),
        "mae_flat": round(mean(flat), 4),
        "mae_temp": round(mean(error), 4),
        "slope_pre_2020": round(calc(2019), 5),
        "slope_full": round(calc(2025), 5),
    }


def run(root):
    temp, hdd = weather(root)
    gas = gas_table(root / "gas-cb.tsv.gz", "cb")

    def pj(name):
        return {k: v[0] / 1e6 for k, v in gas[name, "G3000"].items() if v[0] is not None}

    dt = monthly(temp, 2026)
    dy = monthly(pj("IC_OBS"), 2026)
    dh = monthly(hdd, 2025)
    di = monthly(pj("STK_CHG_MG"), 2026, 2026)
    flags = Counter(
        v[1] or "unflagged"
        for k, v in gas["IC_OBS", "G3000"].items()
        if k in [p for year in range(2013, 2027) for p in months(year, range(4, 11))]
    )
    validation = {}
    observed = {}
    for group, which in GROUPS.items():
        check = score(dt, dy, which)
        validation[group] = {"pj": check, "hdd": score(dt, dh, which)}
        for m in which:
            observed[str(m)] = {
                "delta_c": round(dt[2026, m], 4),
                "deliveries_pj": round(dy[2026, m], 4),
                "slope_times_change_pj": round(dt[2026, m] * check["slope_full"], 4),
                "pre_2020_slope_effect_pj": round(dt[2026, m] * check["slope_pre_2020"], 4),
                "net_injection_change_pj": round(di[2026, m], 4),
            }
    cases = {}
    for key, which in QUARTERS.items():

        def effect(year_key, period=which):
            return sum(
                dt[2026, m] * validation[group]["pj"][year_key]
                for group, season in GROUPS.items()
                for m in period
                if m in season
            )

        deliveries = sum(dy[2026, m] for m in which)
        estimated = effect("slope_full")
        cases[key] = {
            "deliveries_pj": round(deliveries, 3),
            "net_injection_change_pj": round(sum(di[2026, m] for m in which), 3),
            "slope_times_change_pj": round(estimated, 3),
            "pre_2020_slope_effect_pj": round(effect("slope_pre_2020"), 3),
            "difference_pj": round(deliveries - estimated, 3),
        }
    return {
        "observed_flags": dict(flags),
        "comparisons": validation,
        "changes": observed,
        "windows": cases,
    }
