"""Check a packer's harvest explanation with volumes from the USDA grower survey."""

import csv
import re
from fractions import Fraction
from io import StringIO
from zipfile import ZipFile

from steel_balance_sources import pages, require
from trade_forecast_data import check

US = "United States"
REGION = ("Minnesota", "Wisconsin")
# Every vegetable with both canning and freezing tonnage, before that split stopped.
PAIRS = {
    "Asparagus": (69, 69),
    "Lima Bean": (98, 337),
    "Snap Bean": (101, 339),
    "Sweet Corn": (110, 347),
    "Green Pea": (116, 356),
    "Spinach": (119, 362),
}


def table(archive, code, release, name="Sweet Corn"):
    names = [n for n in archive.namelist() if n.endswith(f"_t{code:03}.csv")]
    check(len(names) == 1, f"Ambiguous NASS table {code}")
    rows = list(csv.reader(StringIO(archive.read(names[0]).decode("cp1252"))))
    # February 2025 CSV incorrectly says 2023 Summary. Use the table dates and PDF.
    require(rows[0][2], f", {release}, by the National Agricultural Statistics Service")
    require(" ".join(r[2] for r in rows[1:3] if r[1] == "t"), name, f"{release - 3}-{release - 1}")
    return rows


def column(rows, label, units, start=0):
    """A single three-year series, checked against its unit row. Preserve suppression."""
    match = []
    current = []
    for row in rows:
        if row[1] == "u":
            current = row[3 + start : 6 + start]
        if row[1] == "d" and re.sub(r" \d+/$", "", row[2]) == label and current == [units] * 3:
            match.append(row[3 + start : 6 + start])
    check(len(match) == 1 and len(match[0]) == 3, f"Nonunique or missing {label} in {units}")
    return [None if v in ("(NA)", "(D)") else Fraction("0" if v == "-" else v) for v in match[0]]


def integers(xs):
    xs = list(xs)
    check(all(x is not None and x >= 0 and int(x) == x for x in xs), "Missing or fractional tons")
    return list(map(int, xs))


def paired_vegetables(folder):
    """National tonnage by end use from two consecutive vintages."""
    result = {}
    with ZipFile(folder / "veg16.zip") as old, ZipFile(folder / "veg17.zip") as later:
        for name, (i, j) in PAIRS.items():
            early = table(old, i, 2016, name)
            revised = table(later, j, 2017, name)
            a = 0 if name == "Asparagus" else 3
            for key in ("Canning", "Freezing"):
                x = column(early, key, "(tons)", a)[1:]
                y = column(revised, key, "(tons)")
                check(x == y[:2] and y[2] is None, "Revised or continued split")
                result[name, key] = integers(x)
            total = column(revised, US, "(tons)")[:2]
            check(
                total
                == [
                    a + b
                    for a, b in zip(result[name, "Canning"], result[name, "Freezing"], strict=True)
                ],
                "Processing total drift",
            )
        corn = table(old, 110, 2016)
        acres = {k: integers(column(corn, k, "(acres)", 3)[1:]) for k in ("Canning", "Freezing")}
        require(later.read("vege_p052_t112.csv").decode("cp1252"), "Estimates discontinued in 2016")
    output = {}
    for key in acres:
        changes = [v[1] - v[0] for (crop, k), v in result.items() if k == key]
        output[key.lower()] = {
            "six_crops": [sum(result[n, key][i] for n in PAIRS) for i in (0, 1)],
            "crops_down": sum(x < 0 for x in changes),
            "sweet_corn": result["Sweet Corn", key],
            "sweet_corn_acres_harvested": acres[key],
        }
    return output


def sweet_corn(folder, release):
    """Crop years, all processors, and a comparison with fresh-market utilization."""
    with ZipFile(folder / f"veg{release % 100}.zip") as source:
        crop, used, split = [table(source, c, release) for c in (218, 220, 347)]
    fresh = integers(50 * x for x in column(split, US, "(1,000 cwt)"))
    proc = integers(column(split, US, "(tons)"))
    utilized = integers([x * 50 for x in column(used, US, "(1,000 cwt)", 3)])
    residual = [u - p - f for u, p, f in zip(utilized, proc, fresh, strict=True)]
    # Quantities sum across rounded estimates. Keep even small differences visible.
    check(max(map(abs, residual)) <= 25, "Check processing units and rounding")
    result = {
        "first_crop": release - 3,
        "us_processing": proc,
        "us_fresh": fresh,
        "us_utilized_minus_both": residual,
    }
    if release == 2026:
        # Minnesota processing itself is withheld in 2024. Compare combined markets.
        check(column(split, "Minnesota", "(tons)")[1] is None, "Revisit suppressed split")
        region = [0, 0, 0]
        land = [0, 0]
        yield_part = [0, 0]
        for state in REGION:
            area = column(crop, state, "(acres)", 3)
            rate = column(crop, state, "(cwt)")
            gross = column(crop, state, "(1,000 cwt)", 3)
            for i in range(3):
                check(area[i] * rate[i] == 1000 * gross[i], "Yield times area")
                region[i] += 50 * gross[i]
                if i:
                    land[i - 1] += (area[i] - area[i - 1]) * rate[i - 1] / 20
                    yield_part[i - 1] += area[i] * (rate[i] - rate[i - 1]) / 20
        result["mn_wi_production_all"] = integers(region)
        result["mn_wi_change_from_area_at_prior_yield"] = list(map(int, land))
        result["mn_wi_change_from_yield_at_current_area"] = list(map(int, yield_part))
        check(all(int(x) == x for x in (*land, *yield_part)), "Non-integral decomposition")
    return result


def yield_section(rows):
    """Green peas also have a utilization block in the same units."""
    (start,) = [
        i
        for i, r in enumerate(rows)
        if r[1] == "h" and r[3:9] == ["Yield per acre"] * 3 + ["Total production"] * 3
    ]
    stop = next(
        (
            i
            for i in range(start + 1, len(rows))
            if rows[i][1] == "h" and "Harvested not sold" in rows[i]
        ),
        len(rows),
    )
    return rows[start:stop]


def two_crops(folder):
    """2018 packing year. Processing includes both canning and freezing."""
    require(
        pages(folder / "senAnnual18.pdf")(4),
        "can manufacturing",
        "new steel tariffs",
        "actively seeking relief",
    )
    require(
        pages(folder / "senAnnual19.pdf")(4),
        "impact of import steel tariffs",
        "case production of canned and frozen vegetables",
        "Minnesota",
        "wet weather",
        "pea production being halved",
        "corn production down almost 20 percent",
    )
    require(pages(folder / "senAnnual20.pdf")(4), "heavy rains", "can or freeze about 91%")
    readings = []
    for release in (2019, 2020):
        issue = pages(folder / f"veg{release % 100}.pdf")
        require(issue(43 + release - 2019), "Sweet Corn Production", "744,006")
        require(issue(60 + release - 2019), "Green Peas", "1,328.2")
        require(issue(61 + release - 2019), "Green Pea Production", "96,503", "(D) Withheld")
        with ZipFile(folder / f"veg{release % 100}.zip") as z:
            data = {}
            span = slice(1, 3) if release == 2019 else slice(0, 2)
            for name, i, j in [("Sweet Corn", 218, 347), ("Green Pea", 315, 356)]:
                crop = table(z, i, release, name)
                split = table(z, j, release, name)
                block = yield_section(crop)
                states = {US: {"processing": integers(column(split, US, "(tons)")[span])}}
                for state in REGION:
                    area = column(crop, state, "(acres)", 3)[span]
                    rate = column(block, state, "(cwt)")[span]
                    gross = integers(v * 50 for v in column(block, state, "(1,000 cwt)", 3)[span])
                    proc = column(split, state, "(tons)")[span]
                    check(
                        gross == [a * r / 20 for a, r in zip(area, rate, strict=True)],
                        "Production units",
                    )
                    no_split = state == "Minnesota" and name == "Green Pea"
                    check((proc[1] is None) == no_split, "Check pea suppression")
                    land = int((area[1] - area[0]) * rate[0] / 20)
                    dy = int(area[1] * (rate[1] - rate[0]) / 20)
                    check(land + dy == gross[1] - gross[0], "Non-integral decomposition")
                    states[state] = {
                        "total": gross,
                        "change_from_area": land,
                        "change_from_yield": dy,
                        "processing": None if no_split else integers(proc),
                    }
                data[name] = states
            readings.append(data)
    check(readings[0] == readings[1], "2018 estimates differ between releases")
    return readings[0]


def harvest(folder):
    require(
        pages(folder / "nist.pdf")(7), "100 pounds = 1 hundredweight", "20 hundredweights = 1 ton"
    )
    prior = pages(folder / "veg25.pdf")
    current = pages(folder / "veg26.pdf")
    require(prior(1), "2024 Summary", "February 2025")
    require(prior(33), "Sweet Corn Production", "2022-2024", "1,874,253")
    require(current(33), "Sweet Corn Production", "2023-2025", "1,912,954", "2,132,472")
    require(current(34), "Represents zero", "Withheld")
    require(current(83), "sample of vegetable growers", "Revision Policy", "sampling variability")
    return {
        "2014_2015": paired_vegetables(folder),
        "2017_2018": two_crops(folder),
        "sweet_corn_by_feb_release": {str(y): sweet_corn(folder, y) for y in range(2023, 2027)},
    }
