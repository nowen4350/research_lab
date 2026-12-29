"""A separate episode where published apparent supply uses customs entries, not deliveries."""

import json
import math
from fractions import Fraction
from zipfile import ZipFile

from steel_balance_cans import compare
from steel_balance_mix import mix_interval, two_years
from steel_balance_sources import pages, readings, require
from steel_balance_trade import TIN, read_month, zipname
from trade_forecast_data import check, tag

PERIODS = ("2014", "2015", "2016", "2016M1-9", "2017M1-9")
CODES = ("721011", "721012", "721210", "721050")


def third(folder):
    """USITC 4795. Retain export-plus-discrepancy as a residual wherever observable."""
    p = pages(folder / "pub4795.pdf")
    for i, title in [(68, "I-6"), (95, "III-3"), (98, "III-5"), (99, "III-6"), (108, "IV-1")]:
        require(p(i), "Table " + title, "2014 2015 2016 2016 2017")
    require(p(51), "second and third reviews", "excluding merchandise", "Japan")
    require(p(107), "three‐fifths", "official import statistics")
    require(p(111), "decreased by 34.5 percent from 2014 to 2016")
    q1, q2, q3 = (p(i).split("Value (1,000 dollars)")[0] for i in (68, 98, 108))
    for item in [q1, q2, q3]:
        require(item, "Quantity (short tons)")
    china = readings(q1, "China", 5)
    imports = readings(q1, "All import sources", 5)
    domestic = readings(q1, "U.S. producers' U.S. shipments", 5)
    market = readings(q1, "Apparent consumption", 5)
    capacity = readings(p(95), "Total capacity", 5)
    production = readings(p(95), "Total production", 5)
    utilization = readings(p(95), "Average capacity utilization", 5, float)
    stock = readings(p(99), "inventories", 5)
    require(p(101), "reported only commercial sales")
    sales_page = p(102).split("Value (1,000 dollars)")[0]
    require(sales_page, "Table III-9", "Quantity (short tons)", "2014 2015 2016 2016 2017")
    sales = readings(sales_page, "Total net sales", 5)
    check(domestic == readings(q2, "U.S. shipments", 5), "US shipments cross-check")
    check(readings(q2, "Export shipments", 5, str) == ["***"] * 5, "Check export coverage")
    check(
        imports == readings(q3, "All import sources", 5) and china == readings(q3, "China", 5),
        "Importer cross-check",
    )
    check(readings(q3, "Japan", 5, str) == ["---"] * 5, "Review scope changed")
    rows = []
    for i, start in enumerate((None, 0, 1, 1, 2)):
        check(market[i] == domestic[i] + imports[i], "Apparent supply identity")
        check(
            round(production[i] / capacity[i] * 100, 1) == utilization[i], "Utilization cross-check"
        )
        build = stock[i] - stock[start] if start is not None else None
        residual = production[i] - domestic[i] - build if build is not None else None
        outside = sales[i] - domestic[i]
        check(
            outside >= 0 and (residual is None or abs(outside - residual) <= 1),
            "Output after stocks and commercial sales disagree",
        )
        rows.append(
            dict(
                net_sales=sales[i],
                sales_minus_us_shipments=outside,
                production=production[i],
                capacity=capacity[i],
                utilization_pct=utilization[i],
                mill_end_inventory=stock[i],
                mill_build=build,
                exports_and_other=residual,
                us_shipments=domestic[i],
                imports_china=china[i],
                imports_other=imports[i] - china[i],
                apparent=market[i],
            )
        )
    differences = {}
    for curr, prev in [(1, 0), (2, 1), (4, 3)]:
        diff = {
            k: rows[curr][k] - rows[prev][k]
            for k in ("production", "us_shipments", "imports_china", "imports_other", "apparent")
        }
        diff["imports"] = diff["imports_china"] + diff["imports_other"]
        check(diff["imports"] + diff["us_shipments"] == diff["apparent"], "Change decomposition")
        differences[PERIODS[curr]] = diff
    gap = 2 * market[0] - market[1] - market[2]
    return {
        "periods": dict(zip(PERIODS, rows, strict=True)),
        "changes": differences,
        "two_year_constant_requirement": gap,
        "min_starting_inventory_if_responding_importers_alone_cover": math.floor(
            Fraction(10000 * gap, 3455)
        ),
    }


def old_detail(folder):
    """A second measurement. Match the same months without ever inventing missing cells."""
    data = {}
    skipped = {}
    lines = 0
    for t in range(36, 81):
        path = folder / zipname(t)
        with ZipFile(path) as z:
            if "fstldata.txt" not in z.namelist():
                skipped[tag(t)] = "absent"
                continue
            dates = {
                s[151:153] + s[146:148]
                for s in z.read("fstldata.txt").decode("latin1").splitlines()
            }
            if dates != {tag(t)}:
                check(len(dates) == 1, "Mixed detail periods")
                skipped[tag(t)] = dates.pop()
                continue
        data[t], _, n = read_month(path, t, omit_japan=True)
        lines += n
    check(
        skipped == {"1509": "absent", "1510": "absent", "1611": "1610", "1703": "1702"},
        "Revisit monthly coverage",
    )
    results = {}
    for start in (48, 60, 72):
        pairs = [i for i in range(start, min(start + 12, 81)) if i in data and i - 12 in data]
        check(pairs, "Empty matched panel")
        diffs = [
            (data[i][k, 0] - data[i - 12][k, 0], data[i][k, 1] - data[i - 12][k, 1])
            for i in pairs
            for k in TIN
        ]
        results[tag(start)[:2]] = {
            "paired_months": len(pairs),
            "china": sum(c for c, _ in diffs),
            "rest_except_japan": sum(x for _, x in diffs),
            "gross_china_loss": sum(max(0, -c) for c, _ in diffs),
            "matched": sum(max(0, min(-c, x)) for c, x in diffs),
        }
    return {"excluded_yymm": skipped, "paired_kg": results, "accepted_detail_lines": lines}


def reported(path, year, flow="M"):
    raw = json.loads(path.read_bytes())
    rows = raw["data"]
    check(
        flow in {"M", "X", "RX"} and raw["count"] == len(rows) == (11 if flow == "M" else 4),
        "Revisit missing subheading",
    )
    out = {}
    for x in rows:
        fixed = {
            "typeCode": "C",
            "freqCode": "A",
            "period": str(year),
            "reporterCode": 842,
            "partner2Code": 0,
            "flowCode": flow,
            "classificationCode": "H4",
            "motCode": 0,
            "customsCode": "C00",
            "qtyUnitCode": 8,
        }
        check(all(x[k] == v for k, v in fixed.items()), "Wrong Comtrade scope or kg unit")
        check(
            x["isOriginalClassification"]
            and x["isReported"]
            and not x["isAggregate"]
            and not x["isNetWgtEstimated"]
            and not x["isQtyEstimated"]
            and x["netWgt"] == x["qty"] == int(x["qty"])
            and x["qty"] > 0,
            "Expected reported physical weights",
        )
        k = x["cmdCode"], x["partnerCode"]
        check(k not in out, "Repeated HS and origin")
        out[k] = int(x["netWgt"])
    if flow == "M":
        expected = {(code, p) for code in CODES for p in (0, 156, 392)}
        check(expected - set(out) == {("721210", 392)}, "Unexpected omission")
    else:
        check(set(out) == {(code, 0) for code in CODES}, "Export group coverage")
    return out


def annual_coatings(folder):
    """For an absent Japan line allow anything up to world less China. No silent zeros."""
    require(pages(folder / "comunits.pdf")(2), "8 kg Weight in kilograms")
    year = [reported(folder / f"com{y}.json", y) for y in (2014, 2015)]
    hs = {}
    for code in CODES:
        (c0, c1) = [d[code, 156] for d in year]
        (x0, x1) = [d[code, 0] - d[code, 156] for d in year]
        (j0, j1) = [d.get((code, 392)) for d in year]
        check(0 <= (j0 or 0) <= x0 and 0 <= (j1 or 0) <= x1, "Origin exceeds total")
        lower = x1 - (j1 if j1 is not None else x1) - x0 + (j0 or 0)
        upper = x1 - (j1 or 0) - x0 + (j0 if j0 is not None else x0)
        hs[code] = (c1 - c0, x1 - x0, lower, upper)

    def aggregate(groups):
        # Componentwise add first, then match inside each group.
        diffs = [tuple(map(sum, zip(*(hs[c] for c in g), strict=True))) for g in groups]

        def cover(j):
            return sum(max(0, min(-x[0], x[j])) for x in diffs)

        return {
            "loss": sum(max(0, -x[0]) for x in diffs),
            "covered_with_japan": cover(1),
            "covered_without_japan": [cover(2), cover(3)],
        }

    return {
        "hs6": aggregate([(x,) for x in CODES]),
        "coatings": aggregate([CODES[:3], CODES[3:]]),
        "china_change": sum(v[0] for v in hs.values()),
        "chromium_china_rest_rest_ex_japan": list(hs["721050"][:3]),
        "tin_china_rest_ex_japan_range": [sum(hs[c][j] for c in CODES[:3]) for j in (0, 2, 3)],
    }


def boundary(folder, early):
    """Alternative trade boundaries. Each combines one mill measure with one trade measure."""
    require(
        pages(folder / "comunits.pdf")(11),
        "Total imports and exports consist of identified sub-flows",
    )
    require(pages(folder / "nist.pdf")(17), "1 short ton (tn) = 32 000 2 000", "907.184 74")
    require(
        (folder / "defs.html").read_text(),
        "Exports (Foreign)",
        "re-exports",
        "Total exports are calculated by adding domestic exports to foreign exports",
    )
    kg_in_ton = Fraction(90_718_474, 100_000)
    prior = pages(folder / "tin201412.pdf")(3)
    year = pages(folder / "tin201512.pdf")(4)
    for page in (prior, year):
        require(
            page,
            "TINPLATE PRODUCTION AND SHIPMENTS",
            "American Iron and Steel Institute",
            "gross weight",
            "Metric tons",
            "2014:",
        )
    require(
        prior,
        "December 4,970 80,800 453 5.6 NA",
        "January–December 32,900 1,040,000 5,700 5.5 1,220,000",
    )
    require(
        year,
        "December 3,110 65,800 384 5.8 85,000",
        "January–December 29,300 831,000 4,710 5.7 1,300,000",
        "January–December 43,800 828,000 5,840 7.2 1,120,000",
    )
    cross = pages(folder / "tinyear2016.pdf")(7)
    require(
        cross,
        "TABLE 6",
        "U.S. EXPORTS OF TIN",
        "2015 2016",
        "Tinplate and terneplate 110,000 r",
        "Source: U.S. Census Bureau",
    )
    periods = early["periods"]
    rows = []
    for y in (2014, 2015):
        values = {
            flow: reported(folder / f"com{tag}{y}.json", y, flow)
            for flow, tag in (("M", ""), ("X", "x"), ("RX", "rx"))
        }
        check(
            all(values["X"][c, 0] >= values["RX"][c, 0] for c in CODES),
            "Reexports exceed total exports",
        )

        def total(flow, codes=CODES, values=values):
            return sum(values[flow][c, 0] for c in codes)

        rows.append(
            {
                "imports": total("M"),
                "exports": total("X"),
                "reexports": total("RX"),
                "plate_imports": total("M", CODES[:3]),
                "plate_exports": total("X", CODES[:3]),
            }
        )
    a, b = rows

    def diff(key):
        return b[key] - a[key]

    sales = periods["2015"]["net_sales"] - periods["2014"]["net_sales"]
    deliveries = periods["2015"]["us_shipments"] - periods["2014"]["us_shipments"]
    plate_net = diff("plate_imports") - diff("plate_exports")
    return {
        "world_2014_2015_kg": rows,
        "net_sales_plus_imports_minus_exports_st": round(
            sales + (diff("imports") - diff("exports")) / kg_in_ton
        ),
        "us_shipments_plus_imports_minus_reexports_st": round(
            deliveries + (diff("imports") - diff("reexports")) / kg_in_ton
        ),
        "plate_aisi_plus_net_trade_kg": plate_net + (1_120_000 - 1_300_000) * 1000,
        "if_incomplete_base_total_used_kg": plate_net + (1_120_000 - 1_220_000) * 1000,
    }


def can_counts(folder):
    food = pages(folder / "food.pdf")(1)
    gen = pages(folder / "general.pdf")
    require(gen(1), "Billion Units", "Total Aerosol")
    require(gen(2), "** Includes Aluminum Aerosol Cans")
    require(food, "Coffee Dairy", "Vegs***", "Human Consumption Pet Total Food")
    years = {}
    for y in (2014, 2015, 2016, 2021, 2022, 2023):
        row = readings(food, str(y), 13, str)
        check(
            [i for i, x in enumerate(row) if x == "****"] == [0, 2, 3, 5, 6],
            "Food aggregation changed",
        )
        fields = {
            "coffee": row[1],
            "fruit": row[4],
            "vegetables": row[7],
            "soups": row[8],
            "other_food": row[9],
            "pet": row[11],
        }
        label = str(y) + ("**" if y <= 2022 else "")
        g = readings(gen(1), label, 5, str)
        check(g[2:4] == ["*", "*"], "General line groups")
        fields.update(aerosol=g[1], other_general=g[4])
        check(all(len(z.split(".")[-1]) == 3 for z in fields.values()), "Unexpected CMI units")
        years[y] = {k: int(x.replace(".", "")) for k, x in fields.items()}
        check(
            abs(sum(years[y].values()) - int(row[12].replace(".", "")) - int(g[0].replace(".", "")))
            <= 2,
            "Components exceed rounding tolerance",
        )
    return years


def demand(folder, early, national, cans):
    units = can_counts(folder)
    levels = {
        **{y: early["periods"][str(y)]["apparent"] for y in (2014, 2015, 2016)},
        **dict(zip((2021, 2022, 2023), national, strict=True)),
    }
    out = {}
    for year in (2015, 2016, 2022, 2023):
        before = year - 1
        pair = {k: (units[before][k], units[year][k]) for k in units[year]}
        if year == 2023:
            # Source flags break. No apples-to-apples general line series here.
            del pair["aerosol"], pair["other_general"]
        a, b = levels[before], levels[year]
        f0, f1 = (cans[str(y)][-1] for y in (before, year))
        target = Fraction(a * f1, f0)
        out[str(year)] = {
            "mix": mix_interval(a, b, pair),
            "food_signed_gap": round(target - b),
            "food_loading_break_even_pct": float(round(100 * (1 - b / target), 3)),
        }
    out["two_year_paths"] = two_years(levels, units, cans)
    out["epa_scale_stress"] = compare(folder, levels, units)
    return out


def history(folder, national, cans):
    prior = third(folder)
    return {
        "earlier_short_tons": prior,
        "paired_detail": old_detail(folder),
        "annual_trade_stress": boundary(folder, prior),
        "annual_comtrade_kg_2014_2015": annual_coatings(folder),
        "mix_sensitivity_short_tons": demand(folder, prior, national, cans),
    }
