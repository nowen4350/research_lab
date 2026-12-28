"""Compare supplier acceptance, plant output, shipments and installations."""

import argparse
import json
import logging
import re
from datetime import date
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, pairwise
from math import ceil
from pathlib import Path
from statistics import mean, median

from pypdf import PdfReader

from data.evidence import anchors, archived, html_text, normalized, read

HERE = Path(__file__).parent
DOCS = HERE / "throughput-files.json"
RESULTS = HERE / "throughput.json"


def fixed(x):
    return round(float(x), 6)


def hundredths(raw):
    x = Decimal(raw) * 100
    if x != int(x):
        raise ValueError(raw)
    return int(x)


def projects(page):
    """Rank, customer, contract month, recognized revenue in 10k CNY,
    then order to dispatch and dispatch to acceptance in 0.01 month.
    Rank is position before removing other kinds of equipment."""
    matches = re.findall(
        r"(\d+)\s+([^0-9]+?公司)\s+(高速极片\s*涂布机|补锂机)\s+"
        r"(?:招投标|商务谈判)\s+([\d,.]+)\s+(\d{4})年(\d+)月\s+"
        r"(\d+\.\d+)\s+(\d+\.\d+)\s+是",
        " ".join(page.split()),
    )
    if [int(row[0]) for row in matches] != list(range(1, 11)):
        raise ValueError(f"Expected ten ranked projects, found {len(matches)}")
    return [
        [
            int(i),
            name.replace(" ", ""),
            f"{y}-{int(m):02}",
            float(amt.replace(",", "")),
            hundredths(first),
            hundredths(last),
        ]
        for i, name, kind, amt, y, m, first, last in matches
        if "涂布机" in kind
    ]


def ranking(page, year):
    if year == 2025:
        rows = re.findall(r"(\d+)\s+([^\d]+?)\s+(\d+\.\d+)\s+[\d.]+%", " ".join(page.split()))
        if [int(i) for i, _, _ in rows] != list(range(1, 16)):
            raise ValueError("Expected 2025 ranks 1 to 15")
        pairs = [(n, q) for _, n, q in rows]
    else:
        table = normalized(page, True).split("2026年1-6月,中国动力电池装车量top15分别是")
        if len(table) != 2:
            raise ValueError("Expected one H1 2026 table")
        pairs = re.findall(r"([^、(]+)\((?:装机量:)?([\d.]+)gwh;", table[1].split("。")[0])
    result = {normalized(n, True): hundredths(q) for n, q in pairs}
    if len(result) != 15 or len(pairs) != 15:
        raise ValueError("Missing or duplicated firm")
    return result


def extract(root):
    records = read(DOCS)
    expected = set(
        [
            "jtfile",
            "catl",
            "power",
            "ipo",
            "ar",
            "h25",
            "h26",
            "a25",
            "rank26",
            "g26",
            "agm26",
            "up",
            "availcase",
        ]
    )
    if set(records) != expected:
        raise ValueError("Source set changed")
    paths = {}
    for key, r in records.items():
        paths[key] = archived(root / "throughput/v1", key, r)
        anchors(paths[key], r, compact=True)
    pages = PdfReader(paths["jtfile"]).pages
    orders = {
        k: projects(pages[i - 1].extract_text())
        for i, k in [(7, "2023"), (6, "2024"), (5, "2025-02")]
    }
    if [len(g) for g in orders.values()] != [9, 8, 10]:
        raise ValueError("Coater counts changed")
    print(len(records), "files,", sum(len(x["checks"]) for x in records.values()), "source checks")
    return {
        "coaters": orders,
        "installed_001_gwh": {
            "2025": ranking(PdfReader(paths["a25"]).pages[27].extract_text(), 2025),
            "2026": ranking(html_text(paths["rank26"]), 2026),
        },
    }


def periods(orders):
    """Keep machine-weighted means (source p. 9) separate from selected rows."""
    averages = {"2023": [651, 1316, 1967], "2024": [738, 1702, 2441], "2025-02": [694, 1856, 2549]}
    result = {}
    for k, group in orders.items():
        pre, post, total = averages[k]
        result[k] = {
            "machine_means_001_month": [pre, post, total],
            "min_pre_cut_to_2023": fixed((pre + post - 1967) / pre),
            "min_post_cut_to_2023": fixed((pre + post - 1967) / post),
            "n": len(group),
            "post_longer": sum(b > a for *_, a, b in group),
            "post_exceeds_2023_total": sum(b > 1967 for *_, b in group),
            "post_median_001_month": median(row[-1] for row in group),
        }
    return result


def compare(rows):
    pre = mean(r[-2] for r in rows)
    post = mean(r[-1] for r in rows)
    return [pre / 100, post / 100, (pre + post) / 100]


def sites(rows):
    batch = [r for r in rows if r[2] == "2022-11"]
    a, b = (
        [r for r in batch if r[1] == site + "时代新能源科技有限公司"] for site in ("宜春", "福鼎")
    )
    if len(a) != 2 or len(b) != 2 or len(batch) != 4:
        raise ValueError("Unexpected November group")
    y, f = compare(a), compare(b)
    gap = f[2] - y[2]
    return {
        "yichun_months": y,
        "fuding_months": f,
        "gap_months": fixed(gap),
        "gap_equal_revenue": fixed(compare([r for r in b if r[3] == a[0][3]])[2] - y[2]),
        "cut_first": fixed(gap / f[0]),
        "cut_second": fixed(gap / f[1]),
        "all_pair_gaps": [fixed(compare([j])[2] - compare([i])[2]) for i in a for j in b],
    }


def reversals(orders):
    # One family of comparisons. A quicker dispatch can still finish later.
    pairs = []
    for k, group in orders.items():
        for left, r in combinations(group, 2):
            if left[2] != r[2] or max(left[3], r[3]) / min(left[3], r[3]) > 1.001:
                continue
            first = left[-2] - r[-2]
            total = sum(left[-2:]) - sum(r[-2:])
            pairs.append(
                [
                    k,
                    left[0],
                    r[0],
                    "tie" if first * total == 0 else "reversed" if first * total < 0 else "same",
                ]
            )
    return pairs


def plant_test():
    """Use next year's actual standard capacity. This favors the capacity model."""
    data = {
        "Zenergy": [[2.2, 1.8, 82.9], [8.4, 3.0, 36.1], [12.7, 7.2, 56.6]],
        "Yinhe": [[2.9, 1.3, 42.6], [6.1, 4.0, 66.1], [6.9, 5.1, 73.5]],
    }
    rows = []
    for name, plant in data.items():
        for year, ((cap, out, u), (new, q, _)) in enumerate(pairwise(plant), 2023):
            estimate = u * new / 100
            # Last printed decimal rounded to nearest in each component.
            lower = (u - 0.05) * (new - 0.05) / 100 - (q + 0.05)
            upper = (u + 0.05) * (new + 0.05) / 100 - (q - 0.05)
            rows.append(
                {
                    "plant": name,
                    "year": year,
                    "q": q,
                    "same_use": fixed(estimate),
                    "flat_output": out,
                    "use_all_added": fixed(out + new - cap),
                    "error_bounds": [fixed(lower), fixed(upper)],
                }
            )
    methods = ["flat_output", "same_use", "use_all_added"]
    return {
        "gwh_capacity_output_pct_2022_24": data,
        "test": rows,
        "mae_gwh": {key: fixed(mean(abs(r[key] - r["q"]) for r in rows)) for key in methods},
        "aggregate_by_year": [
            [yr, *[fixed(sum(r[k] for r in rows if r["year"] == yr)) for k in ("q", "same_use")]]
            for yr in (2023, 2024)
        ],
    }


def labor():
    """Group employee proxy, never hours or EV-line staffing."""
    a, b, c, d = 4033, 5224, 6684, 7598
    ratio = Fraction(1113, 763)
    threshold = (c - ratio * a) / (ratio * (b - a) - (d - c))

    def change(r, x, y):
        return fixed(100 * (r * x / y - 1))

    return {
        "employees": [a, b, c, d],
        "ev_gwh": [7.63, 11.13],
        "ev_growth_pct": fixed(100 * (ratio - 1)),
        "end_headcount_growth_pct": fixed(100 * (d / b - 1)),
        "ev_per_end_pct": change(ratio, b, d),
        "ev_per_midpoint_pct": change(ratio, a + b, c + d),
        "ev_per_mean_pct_range": [change(ratio, a, d), change(ratio, b, c)],
        "common_hire_weight_break_even": fixed(threshold),
        "all_per_end_pct": change(1.661, b, d),
        "all_per_midpoint_pct": change(1.661, a + b, c + d),
        "all_minus_ev_growth_gwh": fixed(13.01 - 13.01 / 1.661 - (11.13 - 7.63)),
    }


def lost_volume(old, new, total_old, total_new, scale):
    """GWh below a reference, allowing any identities in the pooled remainder.

    Common names are fixed. Coarsen everything else to one unlabelled pool.
    The endpoints allow full matching of that pool or wholly separate names.
    """
    common = old.keys() & new.keys()
    if not common or min(scale, total_old, total_new) <= 0:
        raise ValueError("Missing common labels or invalid reference")
    pool_before = (total_old - sum(old[k] for k in common)) * scale
    pool_after = total_new - sum(new[k] for k in common)
    if min(pool_before, pool_after) < 0:
        raise ValueError("Common volume exceeds total")
    gap = sum(max(0, scale * old[k] - new[k]) for k in common)
    return [fixed((gap + max(0, pool_before - pool_after)) / 100), fixed((gap + pool_before) / 100)]


def installations(ranks):
    old, new = (ranks[x] for x in ("2025", "2026"))
    market = Fraction(3356, 2996)
    common = sorted(old.keys() & new.keys())
    residual = {k: fixed((new[k] - old[k] * market) / 100) for k in common}
    target = "正力新能"
    delta = new[target] - old[target]
    # Independent rounding bounds on 2-decimal firm, 1-decimal market.
    x, y = old[target] / 100, new[target] / 100
    low = 1 - (x + 0.005) * (335.65 / 299.55 - 1) / (y - x - 0.01)
    high = 1 - (x - 0.005) * (335.55 / 299.65 - 1) / (y - x + 0.01)
    return {
        "matched": len(common),
        "market_gwh": [299.6, 335.6],
        "contractions_gwh": lost_volume(old, new, 29960, 33560, 1),
        "from_constant_shares_gwh": lost_volume(old, new, 29960, 33560, market),
        "labels_only_2025": sorted(old.keys() - new.keys()),
        "labels_only_2026": sorted(new.keys() - old.keys()),
        "gwh_change": {k: (new[k] - old[k]) / 100 for k in common},
        "above_market_gwh": residual,
        "beat_market": sum(r > 0 for r in residual.values()),
        "zenergy_constant_share_increment_gwh": fixed(old[target] * (market - 1) / 100),
        "zenergy_residual_fraction": fixed((new[target] - old[target] * market) / delta),
        "rounding_only": [fixed(low), fixed(high)],
        "incompatible_differences_gwh": [fixed(11.13 - v) for v in (y, 11.928)],
    }


def recovery(availability, before=600, after=8):
    """Share of downtime that must be eligible to equal a 220 to 230 rate step."""
    if not (0 < availability < 1 and 0 <= after < before):
        raise ValueError("Need some downtime and a strictly shorter analysis")
    down = 1 - availability
    reduction = Fraction(before - after, before)
    target = Fraction(10, 230)
    return {
        "required_share": fixed(target / (down * reduction)),
        "minimum_per_1000": ceil(target * 1000 / (down * reduction)),
        "fixed_incident_count_share": fixed(availability * Fraction(10, 220) / (down * reduction)),
        "all_downtime_removed_gain_pct": fixed(100 * down / availability),
        "one_tenth_affected_gain_pct": fixed(100 * (1 / (1 - down * reduction / 10) - 1)),
    }


def analysis(tables):
    orders = tables["coaters"]
    dispatch, commission, launch, signoff = [
        date.fromisoformat(d) for d in ("2022-10-05", "2023-04-07", "2023-05-09", "2023-05-31")
    ]
    return {
        "periods": periods(orders),
        "november": sites(orders["2024"]),
        "matched_pairs": reversals(orders),
        "mixer_days": {
            "dispatch_to_commission": (commission - dispatch).days,
            "commission_to_acceptance": (signoff - commission).days,
            "launch_to_acceptance": (signoff - launch).days,
        },
        "plants": plant_test(),
        "labor": labor(),
        "market": installations(tables["installed_001_gwh"]),
        "service": {
            "q4_2024": recovery(Fraction(935, 1000)),
            "instant": recovery(Fraction(935, 1000), 600, 0),
            "q4_2019": recovery(Fraction(82, 100)),
            "benchmark_good_rate_equal_yield": fixed(0.935 * 230),
        },
    }


def compare_proof(summary, orders):
    lean = " ".join((HERE.parents[1] / "proofs/Studies/Throughput.lean").read_text().split())
    row = next(r for r in orders["2025-02"] if r[0] == 7)
    p, q = row[-2:]
    total = summary["periods"]["2023"]["machine_means_001_month"][2]
    for formula in [
        f"{total} < ({p} - cut) + {q}",
        *[
            f"matchesRate 220 10 (1000 * 1000 * 600) (65 * k * {factor}) ↔ "
            f"{summary['service'][name]['minimum_per_1000']} ≤ k"
            for name, factor in [("q4_2024", "(600 - 8)"), ("instant", "600")]
        ],
    ]:
        if formula not in lean:
            raise ValueError(f"Lean comparison disagrees with {formula}")


def score(observed=None):
    """Freeze H1 2027 predictions. An absent outcome cannot count as a success."""
    lock = read(HERE / "throughput-prediction.json")
    x = lock["input"]
    base = x["h1_2026_delivered_gwh"]
    forecasts = {
        "flat": base,
        "proportional": round(
            base * (1 + x["announced_increment_annual_gwh"] / x["announced_base_annual_gwh"]), 2
        ),
        "growth": round(base * (1 + x["h1_2026_yoy_pct"] / 100), 2),
    }
    if forecasts != lock["forecast_gwh"] or lock["primary"] != "proportional":
        raise ValueError("Forecasts disagree with the forward protocol")
    if observed is None:
        return {"status": "open", "forecast_gwh": forecasts}
    y = Decimal(str(observed))
    if not y.is_finite() or y < 0:
        raise ValueError("Invalid group deliveries")
    errors = {k: abs(y - Decimal(str(v))) for k, v in forecasts.items()}
    return {
        "absolute_error_gwh": {k: float(v) for k, v in errors.items()},
        "closest": [k for k, v in errors.items() if v == min(errors.values())],
    }


def main():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--deliveries", type=Decimal, help="Score a supplied H1 2027 outcome in GWh"
    )
    opt = parser.parse_args()
    print(score(opt.deliveries))
    if opt.write and not opt.root:
        parser.error("Re-extract the tables before writing")
    tables = extract(opt.root) if opt.root else read(RESULTS)["tables"]
    summary = analysis(tables)
    compare_proof(summary, tables["coaters"])
    result = {"tables": tables, "results": summary}
    if opt.write:
        RESULTS.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    if read(RESULTS) != result:
        raise ValueError("Table extraction or calculated results changed")
    print("27 coater rows, 4 plant-years, 2 top-15 tables, 3 Lean checks")


if __name__ == "__main__":
    main()
