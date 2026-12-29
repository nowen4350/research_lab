"""Cross-examine a port claim with entries, vessel weights and the orders in the record."""

import json
import re
from collections import Counter
from datetime import date
from decimal import Decimal

from steel_balance_census import (
    BLOCKS,
    CN,
    CONS,
    GEN,
    PLATE_CODE,
    WORLD,
    exhaustive,
    read_report,
    reconcile,
    requests,
)
from steel_balance_routes import VESSEL, combine, crosswalk, geography
from steel_balance_sources import compact, number, pages, require
from trade_forecast_data import check

M = "37"
TURKEY = "Turkey"
FIRST = 202011
END = 202207
TIMES = BLOCKS["2019"] + BLOCKS["2023"]


def plan(form, ports):
    """The list of possible ports can include two in one district."""
    raw = form["Ports"].split(", ")
    check(len(raw) % 2 == 0, "Incomplete port name")
    chosen = [ports.get(", ".join(raw[j : j + 2])) for j in range(0, len(raw), 2)]
    check(
        chosen and None not in chosen and len(chosen) == len(set(chosen)),
        "Unrecognized or repeated port",
    )
    ships = number(form["ExclusionExplanation_ShipmentQtyEstimate"])
    check(ships > 0, "No estimate")
    return ships, {k[:2] for k in chosen}


def claims(cases, forms, dates, ports):
    selected = {i: r for i, r in cases.items() if r.hts == PLATE_CODE}
    check(len(selected) == 6, "Revisit tinplate filings")
    trips = {}
    for i, r in selected.items():
        when = r.filed.year * 100 + r.filed.month
        trips.setdefault(when, []).append((r, *plan(forms[i], ports)))
    early, october, jan, march = [trips[t] for t in (202105, 202110, 202201, 202203)]
    check(len(early) == len(jan) == len(march) == 1 and len(october) == 3, "Dates")
    check(
        all((i in dates) == (r.filed != date(2021, 5, 26)) for i, r in selected.items())
        and all(
            forms[i]["PublicStatus"] == ("Denied" if i in dates else "Granted") for i in selected
        ),
        "Separate the earlier grant",
    )
    check(
        all(ships == 1 and ds == {M} for _, ships, ds in early + october)
        and Counter(r.origin for r, _, _ in october) == {TURKEY: 2, CN: 1}
        and early[0][0].origin == TURKEY
        and jan[0][0].origin == CN
        and march[0][0].origin == TURKEY,
        "Origin, shipment or route changed",
    )
    check(
        jan[0][1:] == (1, {"20", "37", "11", "41"})
        and march[0][1:] == (4, {"20", "37", "11", "41", "17", "13", "39"}),
        "Recheck additional ports",
    )
    for r, _, _ in october + jan:
        check(
            r.width == (Decimal("820"), Decimal("825"))
            and r.thickness == (Decimal("0.15494"), Decimal("0.17018"))
            and r.tensile == "586.05"
            and not r.laminate,
            "Dimensions or strength",
        )
    qty = {r.kg for r, _, _ in october}
    check(
        len(qty) == 1 and all(r.filed == date(2021, 10, 21) for r, _, _ in october), "October lots"
    )
    check(
        early[0][0].width == (Decimal("822.325"),) * 2
        and early[0][0].thickness == october[0][0].thickness,
        "Earlier dimensions",
    )
    return early[0][0].kg, qty.pop(), jan[0], march[0]


def other_headings(folder, districts, dist):
    reports, countries = requests(folder)
    place = {M: districts[M]}
    pair = []
    for tag, times in (("monthly", BLOCKS["2019"]), ("annual", range(2019, 2023))):
        body = dict(
            reports["uto_i_2019.json"],
            district=[M],
            countries=list(countries),
            time=list(map(str, times)),
        )
        data = read_report(
            folder,
            f"uto_mil_extra_{tag}.json",
            body,
            countries,
            districts=place,
            sparse=tag == "monthly",
        )
        cells = {(t, h, c, m): v for (t, h, c, m, _), v in data.items()}
        pair.append(cells)
    rows, annual = pair
    dates = {k[0] for k in rows}
    reconcile(rows, annual, dates, ())
    diff = Counter()
    for (t, h, c, m), v in rows.items():
        diff[t, h, m] += v if c == WORLD else -v
    check(
        not any(diff.values()) and all((t, h, WORLD, m) in rows for t, h, m in diff),
        "District world balance",
    )
    checks = len(diff)
    check(
        {(t, M, c, m): v for (t, h, c, m), v in rows.items() if h == PLATE_CODE}
        == {k: v for k, v in dist.items() if k[1] == M and k[0] < 202301},
        "One-district cross-check",
    )
    return {
        "months_with_rows": len(dates),
        "monthly_fields": len(rows),
        "annual_fields": len(annual),
        "world_checks": checks,
        "other_codes_China": {
            m: sum(v for (_, h, c, f), v in rows.items() if h != PLATE_CODE and c == CN and f == m)
            for m in (GEN, CONS)
        },
        "other_codes_world": sum(
            v for (_, h, c, f), v in rows.items() if h != PLATE_CODE and c == WORLD and f == CONS
        ),
    }


def channels(folder, districts, locations):
    checks = {}
    lake = {p: n for d, _, p, n in locations if d == M}
    check(len(lake) == 6 and lake["3701"] == "Milwaukee, WI (Port)", "District 37")
    dist = {}
    weights = {}
    for year, scope in (("2019", "earlier_district"), ("2023", "all_district")):
        counts, cells = geography(folder, scope, year, districts, False)
        checks.update(counts)
        dist.update(cells)
        counts, cells = geography(folder, "lake_" + year, year, lake, True, sparse=True)
        checks.update(counts)
        weights.update(cells)
    check({k[1] for k in weights} == {"3701"}, "Recheck six ports")
    net = combine(dist, {M})
    gross = combine(weights, lake)
    # Match presences, never quantities, between the selections.
    marked = [
        {(t, c) for (t, c, f), v in source.items() if f == m and v > 0}
        for source, m in ((net, CONS), (net, GEN), (gross, VESSEL))
    ]
    check(marked[0] == marked[1] == marked[2], "Different entry and vessel periods")
    reports, countries = requests(folder)
    q = "uto_i_2019.json"
    old = read_report(folder, q, reports[q], countries)
    us = combine(dist, districts)
    checks["national_2019_22"] = exhaustive(
        {(t, PLATE_CODE, c, m): v for (t, c, m), v in us.items() if t < 202301},
        {k: v for k, v in old.items() if k[1] == PLATE_CODE},
    )
    checks["paired_origin_or_world_months"] = len(marked[0])
    checks["six_codes_2019_22"] = other_headings(folder, districts, dist)
    return dist, net, gross, us, checks


def exposure(dist, source, start, end, places, lots, kg):
    """Coarse upper limits. A lot must fit in one district-month, multiple lots may share it."""
    check(
        start <= end and len(places) > 0 and lots > 0 and kg > 0,
        "Choose a window and positive lots",
    )
    items = [
        v
        for (t, d, c, m), v in dist.items()
        if start <= t <= end and d in places and c == source and m == CONS and v > 0
    ]

    # With freely unequal lots, take up to the largest n distinct buckets.
    def slots(pct):
        return sum(v * lots * 100 // (kg * pct) for v in items)

    return dict(
        requested=kg,
        lots=lots,
        positive_cells=len(items),
        kg=sum(items),
        top_kg=sum(sorted(items, reverse=True)[:lots]),
        slots_equal=slots(100),
        slots_equal_90pct=slots(90),
    )


def june(dist, districts):
    """One heading's national offset against locations with an actual Chinese decline."""

    def delta(d, c):
        return dist.get((202106, d, c, CONS), 0) - dist.get((202006, d, c, CONS), 0)

    china = {d: delta(d, CN) for d in districts}
    other = {d: delta(d, WORLD) - v for d, v in china.items()}
    check(
        {districts[d] for d, v in china.items() if v < 0} == {"Baltimore, MD", "Cleveland, OH"},
        "Recheck districts with losses",
    )
    return {
        "world": sum(delta(d, WORLD) for d in districts),
        "China": sum(china.values()),
        "Turkey": sum(delta(d, TURKEY) for d in districts),
        "China_loss_districts": sum(v < 0 for v in china.values()),
        "gross_China_loss": sum(max(0, -v) for v in china.values()),
        "same_district_overlap": sum(max(0, min(-v, other[d])) for d, v in china.items()),
        "Turkey_in_losing_districts": sum(
            max(0, delta(d, TURKEY)) for d, v in china.items() if v < 0
        ),
        "Milwaukee_Turkey": delta(M, TURKEY),
        "Milwaukee_world": delta(M, WORLD),
        "Milwaukee_China_both_months": sum(dist.get((t, M, CN, CONS), 0) for t in (202006, 202106)),
    }


def dates_and_docks(folder, net, gross):
    ruling = pages(folder / "sen23cit.pdf")
    require(ruling(7), "April 9, 2022", "April 30, 2022", "July 9, 2022")
    require(ruling(8), "November 20, 2020, April 22, 2021, and May 3, 2021")
    require(
        pages(folder / "sen24cit.pdf")(17), "March 2022 Requests", "fulfilled by foreign suppliers"
    )
    require(pages(folder / "senfc.pdf")(2), "prime electrolytic tinplate from China and Turkey")
    for name in ("milSEA21.pdf", "milSEA25.pdf"):
        page = pages(folder / name)(11)
        require(
            page,
            "ACTUAL OPENING AND CLOSING DATES",
            "2021 March 22 January 1 286 March 19 January 7 295",
        )
    require(page, "2025 March 22 January 11 296 March 22 January 13 298")
    dock = pages(folder / "milslides.pdf")
    require(dock(10), "Rail deliveries of steel")
    table = compact(dock(9))
    require(table, "2021 2020 Change", "Total Municipal Port 1,804,973 2,148,200 -34,610")
    items = re.findall(r" Steel ([\d,]+) ([\d,]+) -13,207 ", table)
    check(len(items) == 1, "Harbor report")
    b, a = map(number, items[0])
    check(a - b == 13207, "Dock series")
    world = {t for t in TIMES if net[t, WORLD, CONS] > 0}
    paired = {t for t in TIMES if gross[t, WORLD, VESSEL] > 0}
    check(world == paired, "Different active months")
    return {
        "years_all_and_only_April_December": sum(
            {t % 100 for t in world if t // 100 == y} == set(range(4, 13))
            for y in range(2019, 2026)
        ),
        "jan_2026_kg": net[202601, WORLD, CONS],
        "dock_steel_tonnage_change_pct": round(100 * (b - a) / a, 3),
        "district_kg_2020_2021": [
            sum(net[t, WORLD, CONS] for t in TIMES if t // 100 == y) for y in (2020, 2021)
        ],
        "port_vessel_kg_2020_2021": [
            sum(gross[t, WORLD, VESSEL] for t in TIMES if t // 100 == y) for y in (2020, 2021)
        ],
    }


def milwaukee(folder, cases, forms, dates):
    districts, _ = crosswalk(folder)
    locations = json.loads((folder / "port_i.json").read_bytes())["data"]
    distinct = Counter(n for _, _, _, n in locations)
    # Des Moines and Omaha each have two codes. No selection by ambiguous name.
    labels = {
        n.removesuffix(" (Port)"): p.zfill(4)
        for d, label, p, n in locations
        if label == districts[d] and d == p.zfill(4)[:2] and distinct[n] == 1
    }
    early, lot, jan, march = claims(cases, forms, dates, labels)
    dist, net, gross, us, checks = channels(folder, districts, locations)

    def row(source, code, m, start, end):
        return sum(source[t, code, m] for t in TIMES if start <= t <= end)

    def gap(source, measure, origin):
        return row(source, origin, measure, FIRST, END)

    china_terms = [t for t in TIMES if net[t, CN, CONS]]
    pre = max(t for t in china_terms if t < FIRST)
    next_date = min(t for t in china_terms if t > END)
    coverage = {
        "previous_and_next": [pre, next_date],
        "previous_china_kg": net[pre, CN, CONS],
        "previous_required_pct": round(100 * lot / net[pre, CN, CONS], 3),
        "district_china_kg": gap(net, CONS, CN),
        "district_general_china_kg": gap(net, GEN, CN),
        "port_vessel_china_kg": gap(gross, VESSEL, CN),
        "national_china_kg": gap(us, CONS, CN),
        "district_china_extended": row(net, CN, CONS, FIRST, 202212),
        "also_chicago_china_kg": gap(combine(dist, {M, "39"}), CONS, CN),
        "district_turkey_kg": gap(net, CONS, TURKEY),
        "port_vessel_turkey_kg": gap(gross, VESSEL, TURKEY),
        "district_world_kg": gap(net, CONS, WORLD),
    }
    turkish = row(net, TURKEY, CONS, 202101, 202112)
    lots = {
        "October_China": exposure(dist, CN, FIRST, END, {M}, 1, lot),
        "October_Turkey_to_April": exposure(dist, TURKEY, 202110, 202204, {M}, 2, 2 * lot),
        "October_Turkey_to_July": exposure(dist, TURKEY, 202110, END, {M}, 2, 2 * lot),
        "Turkey_if_add_May": dict(
            all_three_asked=2 * lot + early, year_2021=turkish, short_by=2 * lot + early - turkish
        ),
    }
    for key, (case, ships, places), t, deadline in (
        ("January_China", jan, 202201, 202204),
        ("March_Turkey", march, 202203, END),
    ):
        lots[key] = {
            label: exposure(dist, case.origin, start, stop, places, ships, case.kg)
            for label, start, stop in (
                ("filing_to_denial", t, deadline),
                ("full_months_before_denial", t + 1, deadline - 1),
                ("filing_to_December", t, 202212),
            )
        }
    return {
        "checks": checks,
        "order_through_last_denial": coverage,
        "quantity_stress": lots,
        "June_2021_change": june(dist, districts),
        "navigation": dates_and_docks(folder, net, gross),
    }
