"""Compare physical net flows and measure instability across Census publications."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import pairwise

from steel_balance_census import (
    CN,
    CONS,
    FOREIGN,
    GEN,
    JP,
    KR,
    TOTAL,
    WORLD,
    documentation,
    panel,
)
from steel_balance_mill import KG_PER_ST, bridge, deltas
from steel_balance_plate import radius, surveys
from steel_balance_quota import releases
from steel_balance_revisions import channel
from steel_balance_trade import FREE, MONTHS, PLATE, TIN, changes, is_offset
from trade_forecast_data import check, tag

YM = {t: int("20" + tag(t)) for t in MONTHS}


def feasible_falls(intervals, include):
    """Extrema of strict falls on one calendar month's chain, in integral kg.

    For each count keep the least and greatest reachable level. The next fall
    only needs a predecessor above the new value. Attainability of its maximum
    is enough. The next nonfall similarly needs only the minimum. Taking the
    hull after a merge is safe even when interior values are unattainable.
    """
    check(
        len(intervals) > 0
        and len(intervals) == 1 + len(include)
        and all(0 <= lo <= hi for lo, hi in intervals),
        "Invalid chain",
    )
    state = {0: intervals[0]}
    for (lo, hi), selected in zip(intervals[1:], include, strict=True):
        new = {}
        for n, (a, b) in state.items():
            for fall, x, y in [(0, max(lo, a), hi), (1, lo, min(hi, b - 1))]:
                if x <= y:
                    k = n + int(selected and fall)
                    prior = new.get(k, (x, y))
                    new[k] = (min(x, prior[0]), max(y, prior[1]))
        state = new
    return min(state), max(state)


def fall_range(levels, selected):
    """One realization per month, shared by every adjacent annual comparison."""
    chains = defaultdict(list)
    for t in sorted(levels):
        chains[t % 12].append(t)
    bounds = [0, 0]
    for chain in chains.values():
        check(all(t - s == 12 for s, t in pairwise(chain)), "Annual comparison gap")
        limits = feasible_falls([levels[t] for t in chain], [t in selected for t in chain[1:]])
        for i in range(2):
            bounds[i] += limits[i]
    return bounds


def monthly_checks(kg, ship, tin):
    """Keep one fixed release vintage of exports. Shipments and coverage do not change."""
    flags = dict(zip(MONTHS[12:], map(is_offset, changes(kg)), strict=True))
    levels = {}
    for t, ym in YM.items():
        if ym not in ship or ship[ym].shipments is None:
            continue
        s = ship[ym].shipments
        x = tin[ym, PLATE, WORLD, TOTAL]
        f = tin[ym, PLATE, WORLD, FOREIGN]
        check(0 <= f <= x <= s, "Export scope")
        g = s + kg[t][PLATE, 0] + kg[t][PLATE, 1]
        levels[t] = dict(
            gross=g, net=g - x, reexports_only=g - f, bounds=(g - radius(s) - x, g + radius(s))
        )
    bounds = {k: x["bounds"] for k, x in levels.items()}
    groups = defaultdict(set)
    cases = {}
    for t, selected in flags.items():
        if t not in levels:
            continue
        c = kg[t][PLATE, 0] - kg[t - 12][PLATE, 0]
        m = c + kg[t][PLATE, 1] - kg[t - 12][PLATE, 1]
        offset = c < 0 <= m
        groups["all"].add(t)
        groups["offset" if offset else "china_fall_total_fall" if c < 0 else "china_not_down"].add(
            t
        )
        if selected:
            groups["original"].add(t)
            if offset:
                groups["both"].add(t)
        if selected and YM[t] in (202106, 202205, 202402, 202404):
            windows = {}
            for n in (1, 3, 6, 12):
                now, previous = range(t - n + 1, t + 1), range(t - n + 1 - 12, t + 1 - 12)

                def diff(key, now=now, previous=previous):
                    return sum(levels[i][key] for i in now) - sum(levels[i][key] for i in previous)

                windows[str(n)] = {
                    "gross": diff("gross"),
                    "net": diff("net"),
                    "reexports_only": diff("reexports_only"),
                    "range": [
                        sum(bounds[i][k] for i in now) - sum(bounds[i][1 - k] for i in previous)
                        for k in (0, 1)
                    ],
                }
            cases[str(YM[t])] = {"china": c, "imports": m, "trailing": windows}
    out = {}
    for name, ts in groups.items():
        counts = {}
        for k in ("gross", "net", "reexports_only"):
            counts[k] = {t for t in ts if levels[t][k] < levels[t - 12][k]}
        out[name] = {
            "months": len(ts),
            **{k: len(v) for k, v in counts.items()},
            "gross_to_net_flips": len(counts["gross"] ^ counts["net"]),
            "feasible_falls": fall_range(bounds, ts),
        }
    check(len(levels) == 64 and out["all"]["months"] == 52 and len(cases) == 4, "Month alignment")
    return {"declines": out, "examples_kg": cases}


def adjust(path, prior, now, a, b):
    """Hold exports exogenous. a and b are overlap fractions now and at baseline."""
    check(
        0 <= a <= 1 and 0 <= b <= 1 and len(prior) == 12 and len(now) == len(path), "Export timing"
    )
    return [
        tuple(
            gain - a * x + b * ref for gain, x, ref in zip(row, now[i], prior[i % 12], strict=True)
        )
        for i, row in enumerate(path)
    ]


def net_closure(new, tin, sales):
    """Repeat the Weirton scenario with the actual monthly export path and later imports."""
    (start,) = [t for t, y in YM.items() if y == 202405]
    loss = F(sales, 12)
    out = {}
    for mode in ("world", "other", "no_china"):
        paths = deltas(new, start, start - 12, 30, mode)
        options = {}
        for label, kind, a, b in [
            ("unadjusted", TOTAL, 0, 0),
            ("minimum", TOTAL, 1, 0),
            ("full", TOTAL, 1, 1),
            ("reexports_only", FOREIGN, 1, 1),
            ("maximum", TOTAL, 0, 1),
        ]:
            x = [
                tuple(F(tin[YM[t], c, WORLD, kind], KG_PER_ST) for c in (PLATE, FREE))
                for t in range(start - 12, start + 30)
            ]
            scenario = adjust(paths, x[:12], x[12:], a, b)
            # a=1,b=0 and a=0,b=1 are adverse and favorable simultaneously
            # at every cumulative deadline, including repeated reference months.
            first = bridge(scenario[:12], loss)
            long = bridge(scenario, loss)
            plate, chrome = map(sum, zip(*scenario[:12], strict=True))
            ceiling = min(F(1), chrome / sales)
            options[label] = {
                "extra_year_one": first["gross_gain"],
                "opening_year_one": first["opening_pooled"],
                "chromium_gain_year_one": round(chrome),
                "max_chromium_pct": float(round(100 * ceiling, 4))
                if ceiling >= max(0, 1 - plate / sales)
                else None,
                "margin_30": long["ending_margin"],
                "opening_30": long["opening_pooled"],
            }
        out[mode] = options
    return out


def compare_reports(tin, d2, quota):
    def total(year, end=12, origin=WORLD, f=CONS, groups=TIN):
        return sum(tin[year * 100 + m, g, origin, f] for g in groups for m in range(1, end + 1))

    periods = [(2020, 12), (2021, 12), (2022, 12), (2022, 6), (2023, 6)]
    masses = [total(y, n, CN) for y, n in periods]
    st = [round(x / KG_PER_ST) for x in masses]
    korea = {}
    for g in TIN:
        imported = total(2018, 12, KR, CONS, [g])
        korea[g] = {
            "general": total(2018, 12, KR, GEN, [g]),
            "consumption": imported,
            "consumption_minus_limit": imported - quota[g],
            "quarters": [
                sum(tin[201800 + m, g, KR, CONS] for m in range(q, q + 3)) for q in (1, 4, 7, 10)
            ],
        }
    first = total(2015, 12, CN) - total(2014, 12, CN)
    missing = sum(
        tin[201500 + m, g, CN, CONS] - tin[201400 + m, g, CN, CONS] for m in (9, 10) for g in TIN
    )
    return {
        "china_D2_periods_kg": masses,
        "china_rounded_st": st,
        "minus_D2_st": [x - y for x, y in zip(st, d2, strict=True)],
        "korea_2018": korea,
        "china_change_2015_other_ten_missing_two_all": [first - missing, missing, first],
        "ex_japan_change_2015": total(2015)
        - total(2014)
        - total(2015, 12, JP)
        + total(2014, 12, JP),
    }


def year2018(folder, tin):
    years, _ = releases(folder)

    def contrast(start):
        def flow(o=WORLD, f=CONS):
            return sum(
                tin[201800 + m, PLATE, o, f] - tin[201700 + m, PLATE, o, f]
                for m in range(start, 13)
            )

        s = sum(years[2018][start - 1 :]) - sum(years[2017][start - 1 :])
        g = flow() + s
        return {
            "korea": flow(KR),
            "china": flow(CN),
            "all": flow(),
            "mills": s,
            "gross": g,
            "net": g - flow(WORLD, TOTAL),
            "reexports_only": g - flow(WORLD, FOREIGN),
        }

    return {str(i): contrast(i) for i in [1, 5, 8]}


def revised(folder, old, kg, d2, quota, sales):
    documentation(folder)
    tin, counts = panel(folder)
    current, audit = channel(old, folder, kg, tin)
    ship, _ = surveys(folder)
    return {
        "plate_inputs": counts,
        "codes_and_revisions": audit,
        "release_checks_kg_unless_st": compare_reports(tin, d2, quota),
        "plate_2018_kg_from_month_through_december": year2018(folder, tin),
        "monthly_flows": {
            "initial": monthly_checks(kg, ship, tin),
            "later": monthly_checks(current, ship, tin),
        },
        "weirton_later_short_tons": net_closure(current, tin, sales),
    }
