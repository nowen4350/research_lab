"""Can US customs quantities reproduce both the harvest totals and the route tests?"""

import csv
import json
from collections import Counter, defaultdict
from datetime import date

from soy_annual import read, trade
from soy_arrival import monthly
from soy_inputs import manifest, verify
from soy_routes import BR, CN, US, delta, max_flow, require, swaps, tonnes
from soy_shipping import CHINA, Load, bounds, changes, dates, first180, ledgers, yearbook
from soy_transit import arrivals, audit, pair


def national(folder, p):
    """Grant the missing-unit sensitivity only to non-seed Schedule B 0095."""
    rows = read(folder / f"us-all-{p}.json", US, p, True)
    dollars, kg, unlabelled = Counter(), Counter(), Counter()
    for r in rows:
        item = r["cmdCode"]
        buyer = r["partnerCode"]
        require(
            r["classificationCode"] == "H6"
            and buyer > 0
            and item in ("1201900005", "1201900095")
            and r["flowCode"] in ("DX", "RX", "M"),
            "US customs scope",
        )
        if r["flowCode"] == "M":
            continue
        q = r["qty"]
        if not r["primaryValue"]:
            require(not q and not r["netWgt"], "Non-empty null line")
            continue
        require(q and q > 0 and q == int(q), "Unusable quantity")
        dollars[buyer] += r["primaryValue"]
        if r["qtyUnitAbbr"] == "kg":
            require(q == r["netWgt"], "Reported kg")
            kg[buyer] += int(q)
        else:
            require(
                r["qtyUnitAbbr"] == "N/A" and not r["netWgt"] and item == "1201900095",
                "Unknown unit",
            )
            kg[buyer] += int(q) * 1000
            unlabelled[buyer] += int(q)
    require(kg and all(i in dollars for i in kg), "No dispatches")
    return kg, dollars, unlabelled, len(rows)


def harmonize(ledger):
    """UN HS partner groups differ from US tariff lines for three destinations."""
    out = Counter()
    for i, val in ledger.items():
        out[{158: 490, 250: 251, 578: 579}.get(i, i)] += val
    return out


def bridge(folder, series, y):
    annual, usd, _, n = national(folder, y)
    kg, dollars, _ = trade(folder, US, y)
    total, values, unknown = Counter(), Counter(), Counter()
    for i in range(1, 13):
        mass, money, unmarked, _ = series[y * 100 + i]
        total.update(mass)
        values.update(money)
        unknown.update(unmarked)
    require(usd == values and harmonize(usd) == dollars, "Monthly money reconciliation")
    if y == 2024:
        require(harmonize(annual) == kg, "Reported kg disagree")
    diff = delta(annual, total)
    literal = {k: v - 999 * unknown[k] for k, v in total.items()}
    return {
        "partners": len(usd),
        "annual_rows": n,
        "monthly_unlabelled": sum(unknown.values()),
        "abs_gap_kg": sum(map(abs, diff.values())),
        "China_gap_kg": diff[CN],
        "if_unlabelled_were_kg_gap_t": tonnes(sum(literal.values()) - sum(annual.values())),
    }


def by_country(folder, loads):
    codes = defaultdict(set)
    with (folder / "PAIS.csv").open(encoding="latin1") as f:
        for r in csv.DictReader(f, delimiter=";"):
            codes[r["NO_PAIS_ING"]].add(r["CO_PAIS_ISON3"])
    names = {r.buyer for r in loads}
    matched = {}
    for name in names:
        (code,) = codes[name]
        matched[name] = int(code)
    require(
        len(set(matched.values())) == len(names) and matched[CHINA] == CN, "MDIC destination map"
    )
    return [r._replace(buyer=matched[r.buyer]) for r in loads]


def clock_cap(u, b):
    """Require all four legs within one block AND feasible on annual net margins."""

    def capacities(usa, bra):
        total = min(max(0, -usa.get(CN, 0)), max(0, bra.get(CN, 0)))
        by_market = {
            k: min(g, -bra.get(k, 0))
            for k, g in usa.items()
            if g > 0 and k != CN and bra.get(k, 0) < 0
        }
        return total, by_market

    def combine(rows):
        merged = Counter()
        for row in rows:
            merged.update(row)
        return merged

    yearly = [combine(x) for x in (u, b)]
    cap, limits = capacities(*yearly)
    arcs = {("start", 0): cap, **{(-i, "end"): x for i, x in limits.items()}}
    for t, rows in enumerate(zip(u, b, strict=True), 1):
        size, markets = capacities(*rows)
        arcs[0, t] = size
        arcs.update({(t, -i): g for i, g in markets.items() if i in limits})
    result = max_flow(arcs, "start", "end")
    upper = swaps({US: yearly[0], BR: yearly[1]})
    require(result <= upper and (len(u) != 1 or result == upper), "Annual cap")
    return result


def same_clock(us, br):
    def blocks(series, length):
        def markets(y, m):
            low, high = bounds(series, dates(y, m, m + length - 1))
            require(low == high, "Partial dispatch block")
            return low

        return [delta(markets(2024, m), markets(2025, m)) for m in range(1, 13, length)]

    return {str(n): tonnes(clock_cap(blocks(us, n), blocks(br, n))) for n in (12, 6, 3, 1)}


def churn(us0, us1, br0, br1):
    """Annual direct exchange, with turnover even on otherwise stable routes."""
    du, db = delta(us0, us1), delta(br0, br1)
    limit = min(max(0, -du.get(CN, 0)), max(0, db.get(CN, 0)))
    scale = 10**6
    target = scale * limit
    shared = (us1.keys() & br0.keys()) - {CN}

    def maximum(ppm):
        # Keep at least (1 - ppm/scale) of each common flow intact.
        kept = scale - ppm
        overlap = sum(
            min(
                scale * us1[j] - kept * min(us0.get(j, 0), us1[j]),
                scale * br0[j] - kept * min(br0[j], br1.get(j, 0)),
            )
            for j in shared
        )
        return min(target, overlap)

    caps = {str(p): round(maximum(p * 10000) / (scale * 1000)) for p in (0, 10, 25, 50, 100)}
    require(maximum(0) == scale * swaps({US: du, BR: db}), "Change-only exchange")

    def least(goal):
        if goal <= 0 or maximum(scale) < goal * scale:
            return None
        lo, hi = -1, scale
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if maximum(mid) < goal * scale:
                lo = mid
            else:
                hi = mid
        return hi

    return {
        "China_cap": tonnes(limit),
        "by_percent": caps,
        "full_at_ppm": least(limit),
        "US_net_recovery_ppm": least(sum(du.values()) - du.get(CN, 0)),
        "Brazil_net_cut_ppm": least(db.get(CN, 0) - sum(db.values())),
    }


def horizon(records, receipts):
    """Smallest permitted maximum delay supporting every 2024-25 arrival."""
    target = [r for r in receipts if r.last.year <= 2025]
    rows = sorted(
        r
        for r in records
        if r.buyer == CHINA
        and r.last >= date(2023, 1, 1)
        and r.first <= date(2025, 12, 31)
        and r.kg
    )
    wanted = sum(q.kg for q in target)

    def residual(limit):
        return wanted - pair(rows, target, 0, limit)

    if residual(365):
        return None
    a, b = -1, 365
    while b - a > 1:
        n = (a + b) // 2
        if residual(n):
            a = n
        else:
            b = n
    require((b == 0 or residual(b - 1) > 0) and not residual(b), "Minimum lag threshold")
    return b


def compute(folder):
    verify(folder, manifest("customs"))
    verify(folder, manifest("arrival"))
    other, _ = ledgers(folder)
    s = {
        int(name[7:13]): national(folder, int(name[7:13]))
        for name in manifest("customs")
        if name.startswith("us-all-") and len(name) == 18
    }
    expected = {
        100 * y + i for y in (2023, 2024, 2025, 2026) for i in range(1, 13) if (y, i) <= (2026, 9)
    }
    require(set(s) == expected, "Missing US customs period")
    release = {
        int(r["period"]): r["lastReleased"][:10]
        for r in json.loads((folder / "us-month-catalog.json").read_bytes())["data"]
    }
    require(
        max(release) == 202610 and all(release[p] <= "2026-12-29" for p in s), "US availability"
    )
    annual = {str(y): bridge(folder, s, y) for y in (2024, 2025)}
    coded = [
        Load(*dates(p // 100, p % 100, p % 100), k, v)
        for p, (d, _, _, _) in s.items()
        for k, v in d.items()
    ]
    named = [r._replace(buyer=CHINA if r.buyer == CN else str(r.buyer)) for r in coded]
    br = by_country(folder, [r for r in other["MDIC"] if r.first.year in (2024, 2025)])
    common = same_clock(coded, br)
    relaxation = churn(
        *(bounds(series, dates(y))[0] for series in (coded, br) for y in (2024, 2025))
    )
    require(common["12"] == relaxation["by_percent"]["0"], "Calendar comparison")
    seasons = {}
    for m, n in ((1, 12), (2, 8), (2, 1), (4, 8), (9, 12), (9, 2), (10, 3), (9, 8), (10, 9)):
        seasons[f"{m:02}-{n:02}"] = changes(named, dates(2024, m, n), dates(2025, m, n))
    my = yearbook(folder, other)
    differences = {}
    for y in (2023, 2024):
        d, _ = bounds(named, dates(y, 9, 8))
        differences[str(y)] = [
            tonnes(v) - ref
            for v, ref in zip((d[CHINA], sum(d.values())), my[str(y)]["ERS"], strict=True)
        ]
    panel, _, _ = monthly(folder)
    us = arrivals(panel, US)
    direct = sorted(r for r in named if r.buyer == CHINA and r.kg)
    result = audit(direct, us)
    lag = {
        k: horizon(rows, arrivals(panel, BR) if k == "MDIC" else us)
        for k, rows in {**other, "customs": named}.items()
    }
    return {
        "unit": "tonnes. Monthly US quantities with N/A on 0095 read as t",
        "months": len(s),
        "records": sum(r[-1] for r in s.values()),
        "last_release": max(release[p] for p in s),
        "bridges": annual,
        "MY_less_ERS_China_world": differences,
        "columns": ["China", "rest", "world", "paired min", "paired max"],
        "2025_start_vs_prior": seasons,
        "first_180_bounds": changes(named, first180(2024), first180(2025)),
        "Brazil_four_legs_block_months": common,
        "Brazil_turnover": relaxation,
        "shipment_compatibility": result,
        "minimum_max_days": lag,
    }
