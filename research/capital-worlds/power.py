"""Score the forecast rules, service transfers and independent power checks."""

import argparse
import json
from operator import eq, ge, le
from pathlib import Path

from carry import apply, choice, repair, sites
from east import compare
from power_records import (
    BA,
    HOURS,
    SOURCES,
    advance,
    annual,
    ceilings,
    china,
    combine,
    grid,
    lock,
    verify,
)
from window import CYCLES, solve, unpack

from data.evidence import read

HERE = Path(__file__).resolve().parent
DATA = HERE / "power-panel.json"
OUT = HERE / "power.json"


def regional(years, base):
    """Check the 2024 cap, the previous year, uncertain hours and revisions."""
    records = {k: {} for k in ("2025", "2026")}
    paths = {}
    for year in (2025, 2026):
        data = {k: v[:8016] for k, v in years[year].items()}
        clean = {k: list(v) for k, v in data.items()}
        # Replace only the flagged October jump. Keep locked outcomes intact.
        if year == 2026:
            t = 7022
            if clean["TVA"][t][0] != 44377:
                raise ValueError("Recheck the anomaly date")
            replacement = (clean["TVA"][t - 1][0] + clean["TVA"][t + 1][0]) // 2
            clean["TVA"][t] = (replacement, None, None)
        variants = {
            "fixed": combine(data, base),
            "optimistic": combine(data, base, optimistic=True),
            "raw_zero": combine(data, base, index=2),
            "raw_full": combine(data, base, index=2, optimistic=True),
            "tva": combine(clean, base),
            "rebuilt": combine(data, ceilings(years[year - 1])),
        }
        paths[str(year)] = variants.pop("fixed")
        calls = lock("carry", read(SOURCES)["documents"])
        for name, variant in variants.items():
            o = apply(variant, calls, 8016)
            records[str(year)][name] = [
                o["missing"],
                o["min"],
                o["total"],
                o["full"],
                *[a[0] for a in o["contracts"]],
                o["contracts"][2][4],
            ]
    return paths, records


def evidence(data, year, b, e):
    """Cross-check linkage of the binding intervals to raw demand."""
    return [
        [
            k,
            max(t[0] for t in rows if t[0] is not None),
            sum(t[0] is None for t in rows[b:e]),
            sum(t[2] is None for t in rows[b:e]),
            sum(t[2] != t[0] for t in rows[b:e]),
        ]
        for k, rows in data[year].items()
    ]


def stale(train, test):
    """Seven-day lag placebo from adjusted demand with no contemporaneous signal."""

    def shift(past, current):
        return [
            (r[0], s[0], r[2])
            for r, s in zip(current, (past + current)[-len(current) - 168 : -168], strict=True)
        ]

    return advance(shift([(None, None, None)] * 168, train), shift(train, test))


def rebuild(root):
    docs = read(SOURCES)["documents"]
    work = root / "power-paths" / "work"
    verify(work, docs)
    yrs = grid(work, docs)
    tests, paths = {}, {}
    for y in (2024, 2025):
        tests[str(y)] = {k: advance(yrs[y - 1][k], yrs[y][k]) for k in BA}
        paths[str(y)] = combine(yrs[y], ceilings(yrs[y - 1]))
    transfer, variants = regional(yrs, ceilings(yrs[2024]))
    hourly_count = sum(HOURS.values()) * len(BA)
    data = {
        "hours": hourly_count,
        "columns": [
            "cap",
            "train pairs",
            "test pairs",
            "missing D",
            "perfect",
            "longest",
            *[
                k + " " + s
                for k in ("simple", "p99", "p95", "p999")
                for s in ("buffer", "delivered", "missed")
            ],
            "zero D",
            "missing F",
        ],
        "rules": tests,
        "lag": {k: stale(yrs[2024][k], yrs[2025][k]) for k in BA},
        "transfer": transfer,
        "sites": sites(yrs, ceilings(yrs[2024])),
        "transfer_fields": [
            "missing hours",
            "minimum",
            "total",
            "full",
            "8",
            "16",
            "24",
            "26",
            "queue at 24",
        ],
        "sensitivity": variants,
        "interval_fields": ["BA", "period max MW", "missing adjusted", "missing raw", "different"],
        "events": [evidence(yrs, 2026, 4353, 4386), evidence(yrs, 2025, 7316, 7341)],
        "jump": [list(t) for t in yrs[2026]["TVA"][7021:7024]],
        "cn": china(work),
        "annual": annual(work),
    }
    print(f"Read {hourly_count} BA-hours, 31 x 8784 modeled hours, six annual series")
    return data, paths


def score_rules(rows, train_hours, hours):
    if set(rows) != set(BA):
        raise ValueError("Missing region")
    good = [r for r in rows.values() if 100 * r[1] >= 99 * train_hours and 100 * r[2] >= 99 * hours]
    return {
        "qualified": len(good),
        "perfect95": sum(r[4] * 100 >= hours * 95 for r in good),
        "perfect8": sum(r[4] >= hours - 8 for r in good),
        "long": sum(r[5] > 4 for r in good),
        **{
            name: sum(r[i + 1] * 100 >= hours * 95 and r[i + 2] <= 8 for r in good)
            for name, i in (("advance", 6), ("buffered", 9), ("p95", 12), ("p999", 15))
        },
    }


def outputs(data, docs):
    pred = lock("power", docs)
    next_calls = lock("carry", docs)
    us = score_rules(data["rules"]["2025"], 8784, 8760)
    cn = data["cn"]
    n_peak = cn["normalized_peak_GW"]
    n_tail = cn["exceed"][0][3]
    scores = {
        **us,
        "peak_pass": int(abs(n_peak - 1451) <= 0.03 * 1451),
        "duration_pass": int(10 <= n_tail <= 99),
    }
    verdict = [
        [k, scores[k], int({">=": ge, "<=": le, "=": eq}[sign](scores[k], v))]
        for k, sign, v in pred
    ]
    carries = {y: apply(rec, next_calls, 8016) for y, rec in data["transfer"].items()}
    t = carries["2026"]
    decisions = choice(t, next_calls)
    east = compare(cn["east"])
    energy = data["annual"]
    extra = energy["CHN"]["Total generation"][1] / energy["USA"]["Total generation"][1]
    growth = []
    for code, demand, change in (("USA", 224, 41), ("CHN", 117, 15), ("CHN", 170, None)):
        g = energy[code]["Total generation"]
        growth.append(
            [
                code,
                demand,
                round(demand / g[0], 6),
                round(change / g[1], 6) if change is not None else None,
            ]
        )
    peak_sum = round(sum(cn["east"]["modeled_peaks_GW"]), 6)
    test = unpack(data["transfer"]["2026"])
    after = [solve(test, d, 0) for d in (0, 4, 5, 24)]
    low = t["contracts"][2]
    investment = repair(data["transfer"]["2026"], data["sites"]["2026"])
    if low[6:8] != [4353, 4386]:
        raise ValueError("Revisit selected failure window")
    return {
        "initial": verdict,
        "passes": sum(row[-1] for row in verdict),
        "rules": {
            "2025": us,
            "lag": score_rules(data["lag"], 8784 - 168, 8760),
            "2024": score_rules(data["rules"]["2024"], 8760, 8784),
        },
        "contract_fields": [
            "pass",
            "urgent fails",
            "backlog over",
            "closing",
            "peak backlog",
            "limit",
            "left",
            "end exclusive",
            "interval supply",
            "urgent gap",
        ],
        "contracts": carries,
        "transfer": decisions,
        "met": sum(row[-1] for row in decisions),
        "cyclic_extra_hours": [0, 4, 5, 24],
        "cyclic": after,
        "east": east,
        "repair": investment,
        "sum_modeled": peak_sum,
        "gross_ratio_increment": round(extra, 6),
        "data_centers": growth,
        "certificates": {
            "rules": [
                us[k] for k in ("qualified", "perfect95", "perfect8", "advance", "buffered", "long")
            ],
            "national": [
                9852100,
                cn["GWh"],
                1451000,
                round(n_peak * 1000),
                n_tail,
                cn["exceed"][1][3],
            ],
            "regions": [
                *cn["east"]["power_10MW"],
                *cn["east"]["energy_100GWh"],
                *cn["east"]["reported_east"],
                round(peak_sum * 1000),
                east["dispatch_instead"],
            ],
            "siting": [east[k] for k in ("gap", "budget", "full_gap_cost", "energy_gap_GWh")]
            + [w for v in east["firm"] for w in v],
            "totals": [
                carries[y][k]
                for y in ("2025", "2026")
                for k in ("hours", "full", "min", "short", "total")
            ],
            "carry": [
                v
                for y in ("2025", "2026")
                for c in carries[y]["contracts"]
                for v in (c[0], c[4], c[5])
            ],
            "short": [*low[6:9], low[4] - low[5], *after[1][:2], *after[2][:2]],
        },
    }


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--root", type=Path)
    mode.add_argument("--build", type=Path)
    args = p.parse_args()
    if args.check:
        panel = read(DATA)
    else:
        panel, cycles = rebuild(args.root or args.build)
        if args.build:
            DATA.write_text(json.dumps(panel, indent=2) + "\n")
            CYCLES.write_text(json.dumps(cycles, indent=2) + "\n")
        elif panel != read(DATA) or cycles != read(CYCLES):
            raise ValueError("Profile extraction changed")
    out = outputs(panel, read(SOURCES)["documents"])
    if args.build:
        OUT.write_text(json.dumps(out, indent=2) + "\n")
    elif out != read(OUT):
        raise ValueError("Service outcomes differ")
    print(
        f"Confirmed {out['passes']}/7 early calls and {out['met']}/5 transfers, six peak histories"
    )


if __name__ == "__main__":
    main()
