"""Trace the two applications' specified ports. Never attribute a shipment to Silgan."""

import json
import re
from collections import Counter
from datetime import date
from fractions import Fraction
from hashlib import sha256
from math import ceil

from steel_balance_buffer import at_rate, change, comparison, flexible_floor, missed_run, reserves
from steel_balance_census import (
    BLOCKS,
    CN,
    CONS,
    GEN,
    URL,
    WORLD,
    canon,
    cell_code,
    date_label,
    requests,
)
from steel_balance_census import PLATE_CODE as PLATE
from steel_balance_deadline import DE, FS, GB, NL, TIMES
from steel_balance_sources import HERE, compact, number, pages, require
from trade_forecast_data import check

PORTS = {
    "2002": "New Orleans, LA",
    "2704": "Los Angeles, CA",
    "2709": "Long Beach, CA",
    "2810": "Stockton, CA",
    "2811": "Oakland, CA",
}
ROUTE = {k[:2] for k in PORTS}
VESSEL = "Vessel SWT (Gen) (kg)"
BOX = "Containerized Vessel SWT (Gen) (kg)"
AIR = "Air SWT (Gen) (kg)"
GROUPS = {
    "China": (CN,),
    "France_Spain": FS,
    "Germany_Netherlands_UK": (DE, NL, GB),
    "Taiwan": ("Taiwan",),
    "other_six_origins": (*FS, DE, NL, GB, "Taiwan"),
    "world": (WORLD,),
}


def crosswalk(folder):
    def html(name):
        return compact(re.sub(r"<[^>]*>", " ", (folder / name).read_text(errors="replace")))

    require(
        pages(folder / "bisuser.pdf")(20),
        "number of shipments and port information",
        "port of entry",
    )
    require(
        pages(folder / "bisoldform.pdf")(2),
        "number of distinct shipments",
        "Destination Port(s) of Entry",
    )
    require(
        pages(folder / "distUTO.pdf")(1),
        "not available at importer/exporter business level",
        "HS Port-level Data",
        "Vessel Shipping Weight",
    )
    require(
        html("utoporttech.html"),
        "Port of Unlading - The port where merchandise is unloaded",
        "not necessarily the same port",
    )
    require(
        html("utosec2.html"),
        "district in which merchandise clears Customs",
        "suppress quantity and/or shipping weight",
    )
    require(html("defs.html"), "normal packaging", "shipping weight may be excluded")
    table = html("distD.html")
    districts = json.loads((folder / "dist_i.json").read_bytes())["data"]
    lookup = dict(districts)
    check(len(districts) == len(lookup) == len(set(lookup.values())) == 44, "District dictionary")
    ports = json.loads((folder / "port_i.json").read_bytes())["data"]
    check(len(ports) == len({x[2] for x in ports}) == 468, "Port dictionary")
    selected = {
        p: n for d, label, p, n in ports if p in PORTS and d == p[:2] and label == lookup[d]
    }
    check(selected == {p: n + " (Port)" for p, n in PORTS.items()}, "Crosswalk mismatch")
    for code, label in PORTS.items():
        require(table, label.upper() + " " + code + " Port")
    return lookup, {p: selected[p] for p in PORTS}


def decode(doc, names, places, periods, port, *, sparse=False):
    """Check each country's reported quantity, including explicit zeros, against world."""
    data = doc["data"]
    check(
        data
        and doc["message"] is None
        and doc["totalRows"] == doc["totalPages"] == 1
        and doc["totalVerticalPages"] == 0
        and doc["totalNodes"] == len(data),
        "Truncated Census response",
    )
    dates = {date_label(t): t for t in periods}
    unique = Counter(names.values())
    measures = (VESSEL, BOX, AIR) if port else (GEN, CONS)
    key = "port_label" if port else "district_label"
    where = {v: k for k, v in places.items()}
    cells = {}
    balance = Counter()
    for r in data:
        t = dates.get(r["time_id"])
        j = where.get(r[key])
        c = r["countries_label"]
        check(j and t and unique[c] == 1, "Unknown origin, period or destination")
        if port:
            check(
                r["commodities_label"].split()[0] == PLATE[:6]
                and number(r[BOX]) <= number(r[VESSEL]),
                "Wrong port heading or container subtotal",
            )
        else:
            cell_code(r["commodities_label"], [PLATE], t, False)
            check(
                r["cty_subco_label"] == "All Country Subcodes"
                and r["rate_prov_label"] == "All Rate Provisions",
                "District filter",
            )
        for m in measures:
            item = t, j, c, m
            check(
                item not in cells and re.fullmatch(r"[0-9]+", r[m]), "Duplicate or blank quantity"
            )
            cells[item] = int(r[m])
            balance[t, j, m] += cells[item] * (1 if c == WORLD else -1)
    check(
        (sparse or {t for t, _, _ in balance} == set(periods))
        and not any(balance.values())
        and all((t, j, WORLD, m) in cells for t, j, m in balance),
        "Missing date or world imbalance",
    )
    return cells, len(balance)


def combine(cells, places):
    sums = Counter()
    for (t, j, c, m), v in cells.items():
        if j in places:
            sums[t, c, m] += v
    return sums


def geography(folder, label, year, places, port, *, sparse=False):
    """Keep sparse winter port data only with exact annual cell reconciliation."""
    reports, countries = requests(folder)
    index = json.loads((HERE / "steel_balance_inputs.json").read_bytes())
    checks = {}
    annual = Counter()
    for n, dates in (("monthly", BLOCKS[year]), ("annual", range(int(year), int(year) + 4))):
        name = f"uto_{label}_{n}.json"
        req = dict(
            reports[f"uto_i_{year}.json"],
            countries=list(countries),
            district=list(places),
            commodities=[PLATE],
            time=list(map(str, dates)),
        )
        if port:
            req = {
                k: v
                for k, v in req.items()
                if k not in ("district", "countrySubcode", "rateProvision")
            }
            req.update(
                dataset="hs_port_i",
                commodities=[PLATE[:6]],
                ports=list(places),
                measures=[VESSEL, BOX, AIR],
            )
        check(
            index["post_sha256"][name] == sha256(canon(req)).hexdigest()
            and index["documents"][name][0] == URL,
            "Changed geography selection",
        )
        cells, count = decode(
            json.loads((folder / name).read_bytes()),
            countries,
            places,
            dates,
            port,
            sparse=port and n == "monthly" and sparse,
        )
        checks[f"{label}_{n}"] = dict(fields=len(cells), world_checks=count)
        if n == "monthly":
            monthly = cells
            for (t, j, c, m), v in cells.items():
                annual[t // 100, j, c, m] += v
        else:
            check(cells == dict(annual), "Geographic annual control")
    return checks, monthly


def data(folder, national):
    districts, ports = crosswalk(folder)
    checks = {}
    result = []
    for label, places, port in (("all_district", districts, False), ("five_port", ports, True)):
        compared, monthly = geography(folder, label, "2023", places, port)
        checks.update(compared)
        result.append(monthly)
    dist, port = result
    country = combine(dist, districts)
    check(
        dict(country) == {(t, c, m): v for (t, _, c, m), v in national.items()},
        "Districts do not add to the national extraction",
    )
    checks["national_fields"] = len(country)
    return (
        checks,
        combine(dist, ROUTE),
        combine(dist, ROUTE - {"20"}),
        country,
        combine(port, PORTS),
    )


def series(source, group, measure):
    return [sum(source[t, c, measure] for c in GROUPS[group]) for t in TIMES]


def paired(seq, a, b):
    return seq[a - 12 : b - 12] + seq[a:b]


def periods(source, measure, start, run):
    w, c = (series(source, group, measure) for group in ("world", "China"))
    s, e = run
    yr = TIMES[start : start + 12]
    a, b = paired(w, start, start + 12), paired(c, start, start + 12)
    out = {"gap_yoy": change(paired(w, s, e), paired(c, s, e)), "year_yoy": change(a, b)}
    taiwan = series(source, "Taiwan", measure)
    out["gap_levels"] = {
        "all_before": sum(w[s - 12 : e - 12]),
        "all": sum(w[s:e]),
        "Taiwan_before": sum(taiwan[s - 12 : e - 12]),
        "Taiwan": sum(taiwan[s:e]),
    }
    if measure in (GEN, CONS):
        out["year_yoy"] = comparison(yr, a, b)
    return out


def checks_by_origin(source, measure, i, j, run):
    a, b = run
    result = {}
    for group in ("China", "France_Spain", "world"):
        v = series(source, group, measure)
        result[group] = {
            "all_endpoint_months": sum(v[i:j]),
            "service_year": sum(v[j : j + 12]),
            "gap": sum(v[a:b]),
            "peak_rolling_year": max(sum(v[k : k + 12]) for k in range(len(v) - 11)),
        }
    return result


def starts(source, first, target):
    # Every complete year beginning after the filing month, including earlier delivery.
    out = {}
    for group in ("China", "France_Spain", "Germany_Netherlands_UK", "Taiwan"):
        v = series(source, group, CONS)
        runs = [v[j : j + 12] for j in range(first, len(v) - 11)]
        needs = [Fraction(target, 12)] * 12
        stats = [reserves(x, needs) for x in runs]
        out[group] = dict(
            windows=len(stats),
            enough_annual=sum(sum(x) >= target for x in runs),
            enough_with_zero_opening=sum(o == 0 for o, _, _, _ in stats),
            minimum_capacity=ceil(min(k for _, k, _, _ in stats)),
            maximum_capacity=ceil(max(k for _, k, _, _ in stats)),
        )
    return out


def blocks(source, since):
    out = {}
    for k in ("China", "France_Spain", "Taiwan", "Germany_Netherlands_UK", "world"):
        v = series(source, k, CONS)
        a, b = missed_run(v[:since])
        out[k] = {
            "earlier_months": b - a,
            "earlier_dates": [TIMES[a], TIMES[b - 1]] if b > a else [],
        }
    return out


def routes(folder, national, case, form):
    checks, district, coast, us, port = data(folder, national)
    date0, date1 = (date.fromisoformat(case["stress"][k]) for k in ("assumed_start", "assumed_end"))
    i = TIMES.index(date0.year * 100 + date0.month)
    j = 1 + TIMES.index(date1.year * 100 + date1.month)
    yr = TIMES[j : j + 12]
    target = case["annual_quantity"]
    lots = number(form["ExclusionExplanation_ShipmentQtyEstimate"])
    check(len(yr) == lots == 12, "Check stated quantity of shipments")
    v = series(district, "China", CONS)
    x, y = missed_run(v[j : j + 12])
    check(0 <= x < y <= 12, "No zero run to challenge")
    run = j + x, j + y
    a, b = run
    controls = {}
    for label, source, measure in (
        ("three", district, CONS),
        ("without_New_Orleans", coast, CONS),
        ("US", us, CONS),
        ("three_general", district, GEN),
        ("five_gross_vessel", port, VESSEL),
    ):
        controls[label] = periods(source, measure, j, run)
    claims = {}
    for label, source, m in (
        ("three", district, CONS),
        ("US", us, CONS),
        ("five_gross_vessel", port, VESSEL),
    ):
        claims[label] = checks_by_origin(source, m, i, j, run)
    stocks = {}
    for label, source in (("three", district), ("US", us)):
        stocks[label] = {
            g: at_rate(yr, series(source, g, CONS)[j : j + 12], target) for g in GROUPS
        }
    available = sum(v[i + 1 : j])
    opening = stocks["three"]["China"]["opening"]
    check(available > 0, "No preceding volume")
    amounts = {
        "opening_pct_of_preceding_four_months": round(100 * opening / available, 3),
        "minimum_in_gap_annual_fixed_plus_minus_50": ceil(
            flexible_floor(12, b - a, target, Fraction(1, 2))
        ),
        "minimum_in_gap_uniform_ten_pct_less": ceil(Fraction(9 * (b - a) * target, 120)),
        "zero_if_exclusively_outside_gap_peak_multiple": round(12 / (12 - (b - a)), 3)
        if b - a < 12
        else None,
        "if_uniform_one_month_late_opening": ceil(
            reserves([0] + v[j : j + 11], [Fraction(target, 12)] * 12)[0]
        ),
        "other_cases_in_gap": sum(series(district, "other_six_origins", CONS)[a:b]),
        "other_cases_same_months_before": sum(
            series(district, "other_six_origins", CONS)[a - 12 : b - 12]
        ),
        "pre_period_China_excluding_filing_month": available,
        "peak_China_two_CA_districts": checks_by_origin(coast, CONS, i, j, run)["China"][
            "peak_rolling_year"
        ],
    }
    return dict(
        checks=checks,
        months=[yr[0], yr[-1]],
        shipments_field=lots,
        longest_China_gap=[TIMES[a], TIMES[b - 1]],
        comparison=controls,
        geography=claims,
        uniform=stocks,
        alternative_timing=starts(district, i + 1, target),
        previous=blocks(district, j),
        sensitivity=amounts,
    )
