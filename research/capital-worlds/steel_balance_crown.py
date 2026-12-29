"""What did the buyer actually claim? Paired Crown requests, compared only once."""

import json
import re
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction as F
from html import unescape
from itertools import accumulate
from math import ceil
from zipfile import ZipFile

from pypdf import PdfReader
from steel_balance_after import GROUPS
from steel_balance_buffer import at_rate
from steel_balance_census import CN, CONS, DATES
from steel_balance_mill import KG_PER_ST
from steel_balance_options import COATING, allocation, comparison
from steel_balance_routes import combine, crosswalk, geography
from steel_balance_sources import compact, digest, number, pages, require
from steel_balance_specs import ER, FIELDS, LIMITS, PLATE, rows
from trade_forecast_data import check

TR, DE = "Turkey", "Germany"
PORTS = {
    "3701": "Milwaukee, WI",
    "4101": "Cleveland, OH",
    "1107": "Camden, NJ",
    "1303": "Baltimore, MD",
}
CROWN = "Crown Cork & Seal USA, Inc."
AMOUNT = "TotalRequestedAnnualExclusionQuantity"
IDENTIFIERS = {
    "ERId",
    "Created",
    "PublishDate",
    "RequestingImporter_OrgLegalName",
    "PreviouslyGrantedER",
}
EXTRAS = (
    *COATING,
    "PreviouslyGrantedER",
    "PublishDate",
    "ExclusionExplanation_Comments",
    "ProductAvailability_ManufacturerComments",
    "ProductAvailability_QualificationComments",
    "ProductAlternatives_PurchaseComments",
    "RequestingImporter_OrgLegalName",
)


def html(folder, name):
    return compact(
        unescape(re.sub("<[^>]*>", " ", (folder / (name + ".html")).read_text(errors="replace")))
    )


def records(z):
    selected = list(rows(z, "ExclusionRequests", (*FIELDS, *EXTRAS), buyer=CROWN))
    forms = {
        r["ERId"]: r for r in selected if r["Created"][:4] == "2024" and r["HTSUSCode"] == PLATE
    }
    check(
        len(selected) == len({r["ERId"] for r in selected}) == 461 and len(forms) == 52,
        "Crown filing universe",
    )
    suppliers = defaultdict(list)
    for r in rows(
        z,
        "ERSourceCountries",
        ("ERID", "OriginCountry", "ExportCountry", "ExclusionQty", "Manufacturer"),
        ids=forms,
    ):
        suppliers[r["ERID"]].append(r)
    limits = defaultdict(dict)
    for table in ("ERProductDimensions", "ERProductStrength"):
        for r in rows(z, table, ("ERID", *LIMITS), ids=forms):
            line = limits[r["ERID"]]
            key = r["_key"].strip()
            check(key not in line, "Repeated property")
            line[key] = (r["_value_min"], r["_value_max"])
    check(forms.keys() == suppliers.keys() == limits.keys(), "Missing origins or dimensions")
    return forms, suppliers, limits, {r["ERId"]: r for r in selected}


def identical(a, b, limits):
    return (
        limits[a["ERId"]] == limits[b["ERId"]]
        and a.keys() == b.keys()
        and all(a[k] == b[k] for k in a if k not in IDENTIFIERS)
    )


def pairs(forms, suppliers, limits):
    turkish = [i for i in forms if any(x["OriginCountry"] == TR for x in suppliers[i])]
    check(len(turkish) == 2, "Turkish cases")
    joined = []
    for i in turkish:
        a = forms[i]
        require(
            a["ProductAvailability_ManufacturerComments"],
            "DNI",
            "domestic production of food cans",
            "U.S. mills cannot meet Crown’s width",
        )
        check(
            a["Ports"]
            == "Milwaukee, WI, Burns Harbor, IN, Cleveland, OH, Camden, NJ, Baltimore, MD"
            and [
                a[ER + k]
                for k in (
                    "ShipmentQtyEstimate",
                    "ShipmentDaysEstimate",
                    "DeliveryEstimate",
                    "ManufactureEstimate",
                )
            ]
            == ["30", "50", "95", "30"]
            and a["PublicStatus"] == "Granted"
            and a["ProductProcessing_Coating_CoatingProduct"] == "Tin",
            "Different route, status or lead time",
        )
        same = [j for j, b in forms.items() if i != j and identical(a, b, limits)]
        check(len(same) == 1, "No unique twin")
        j = same[0]
        check(
            a["RequestingImporter_OrgLegalName"].strip()
            != forms[j]["RequestingImporter_OrgLegalName"].strip(),
            "Common importer",
        )
        for key, country, plant, created, published in [
            (i, TR, "Tosyali Toyo", "2024-07-19", "2024-07-22"),
            (j, DE, "Thyssenkrupp", "2024-08-23", "2024-08-26"),
        ]:
            check(len(suppliers[key]) == 1, "Multi-origin")
            row = suppliers[key][0]
            check(
                row["OriginCountry"] == row["ExportCountry"] == country
                and row["Manufacturer"] == plant
                and row["ExclusionQty"] == a[AMOUNT]
                and forms[key]["Created"][:10] == created
                and forms[key]["PublishDate"] == published,
                "Unexpected manufacturer, date or amount",
            )
        spec = limits[i]
        check(
            spec["YieldStrength"] == ("276", "374")
            and spec["TensileStrength"] == ("337", "434")
            and spec["Width"] == ("1201", "1205"),
            "Unexpected specification",
        )
        joined.append((number(a[AMOUNT]), number(a[ER + "AvgAnnualConsumption"]), spec))
    check(len({s["Thickness"] for _, _, s in joined}) == 2, "Gauge repetition")
    return joined


def capable(spec, thickness, low, high):
    """Published rectangular range contains the whole requested rectangle."""

    def fits(interval, requested):
        a, b = map(Decimal, interval)
        lo, hi = map(Decimal, requested)
        check(0 < a <= b and 0 < lo <= hi, "Invalid dimensions")
        return a <= lo and hi <= b

    return fits(thickness, spec["Thickness"]) and fits((low, high), spec["Width"])


def catalog(folder, joined):
    require(html(folder, "rasselDWI"), "D&I food cans", "drawn and wall ironed")
    # Manually read the two rows in Dimensions (PDF page 17). Bind that
    # review to one exact edition even if the input register is refreshed.
    check(
        digest(folder / "rassel.pdf")
        == "a10d8b4c001281bbdce095b572f560174c2ebc5d7ead944a02e9e3c982631730",
        "Re-read German coil and sheet ranges",
    )
    german = [(("0.200", "0.379"), 600, 1220), (("0.200", "0.499"), 600, 1140)]
    text = compact(
        PdfReader(folder / "toyo25.pdf").pages[13].extract_text(extraction_mode="layout")
    )
    require(text, "Single Reduced", "0,260 - 0,449 700 1235 700 1175")
    turkish = [(("0.260", "0.449"), 700, 1235), (("0.260", "0.449"), 700, 1175)]
    return {
        key: [sum(capable(spec, *limits) for _, _, spec in joined) for limits in bounds]
        for key, bounds in ((TR, turkish), (DE, german))
    }


def buyer(folder):
    require(html(folder, "crownToledo"), CROWN + ", an affiliate of Crown Holdings")
    require(
        html(folder, "crown25web2"),
        "increased shipments of both beverage and food cans in North America",
    )
    require(
        html(folder, "crown25web3"),
        "higher shipments in European Beverage and North American food can",
    )
    require(
        html(folder, "crownCMC2"),
        "For the three and six months ended June 30, 2025 compared to 2024",
        "food can, aerosol can and closures businesses in North America",
        "pet food can line to its Dubuque, Iowa plant in 2024",
        "higher food can volumes of 7% and 11%",
        "closure of the food can plant in La Villa, Mexico",
    )
    require(
        html(folder, "crownCMC3"),
        "For the nine months ended September 30, 2025 compared to 2024",
        "7% higher North America food can volumes",
    )
    require(
        html(folder, "cckfool3"),
        "vegetables in Q2, pretty constant volume in Q3",
        "efficiency gain here in Q3 in food",
    )
    signed = pages(folder / "crown25.pdf")
    require(signed(6), "strong vegetable and pet food volumes")
    require(signed(50), "5% higher North America food can volumes")
    return {"q2": 7, "h1": 11, "nine_months": 7, "annual": 5}


def china_width(doc, observed):
    """Outer ceiling among surveyed importers. Only uses levels and published rank."""
    require(
        doc(100),
        "U.S. producers’ distribution was limited to two categories",
        "in other tinplate and *** percent in other TFS",
        "majority of D&I tinplate",
    )
    require(
        doc(103),
        "China and Turkey also showed most shipments below 39 inches",
        "45 inches and greater",
    )
    for page, num, origin in [(208, 2, CN), (210, 4, TR)]:
        require(
            doc(page),
            f"Table D.{num}",
            f"from {origin} U.S. shipments",
            '45" and greater Quantity *** *** *** *** ***',
        )
    directions = observed["changes_order_2023_25_2023_24_2024_25"]
    check(
        directions["China share"] == "--+"
        and directions["market"] == "+-+"
        and directions[GROUPS[1] + " share"] == "+++",
        "Survey inequality",
    )
    s, n = (observed["surveys"][key]["us_shipments"] for key in GROUPS[:2])
    check(min(s[0], n[1]) > 0 and n[2] > n[1], "Wrong survey levels")
    bound = F(2 * s[0] + 1, 2) * F(2 * n[2] + 1, 2 * n[1] - 1) * KG_PER_ST
    return {
        "all_widths_below": ceil(bound),
        "if_under_39_at_least_as_large_as_45_plus_below": ceil(bound / 2),
    }


def break_even(entries, kg):
    """Minimum constant usable fraction, rounded up in parts per million. None = no finite value."""
    check(len(entries) == 12 and min(entries) >= 0 and kg > 0, "Annual supply required")

    def ppm(rate):
        return ceil(F(kg * 1_000_000, 12) / rate) if rate else None

    return {
        "full_year": ppm(F(sum(entries), 12)),
        "from_zero_carry_allowed": ppm(
            min(F(total, i) for i, total in enumerate(accumulate(entries), 1))
        ),
        "no_carry": ppm(min(entries)),
    }


def windows(sums, origin, target):
    months = [t for t in DATES if t >= 202407]
    readings = []
    for i in range(len(months) - 11):
        dates = months[i : i + 12]
        values = [sums[t, origin, CONS] for t in dates]
        stats = at_rate(dates, values, target)
        readings.append((sum(values), stats["opening"], stats["required_capacity"]))
    check(len(readings) == 17 and months[-1] == 202610, "Incomplete rolling years")
    mass, opening, capacity = zip(*readings, strict=True)
    return {
        "starts": len(readings),
        "annual_range": [min(mass), max(mass)],
        "annual_enough": sum(x >= target for x in mass),
        "zero_opening_enough": opening.count(0),
        "opening_range": [min(opening), max(opening)],
        "capacity_range": [min(capacity), max(capacity)],
    }


def crown(folder, doc, observed):
    with ZipFile(folder / "bis.zip") as z:
        forms, suppliers, limits, all_forms = records(z)
        wide, options = comparison(z, folder, forms, suppliers, limits, all_forms)
    joined = pairs(forms, suppliers, limits)
    requested = sum(x for x, _, _ in joined)
    reported = sum(x for _, x, _ in joined)
    check((requested, reported) == (105_000_000, 90_000_000), "Crown scales")
    require(html(folder, "portIndiana"), "Burns Harbor", "serving Chicago metropolitan area")
    ports = json.loads((folder / "port_i.json").read_bytes())["data"]
    check(
        {p: name for d, _, p, name in ports if p in PORTS and p[:2] == d}
        == {p: n + " (Port)" for p, n in PORTS.items()}
        and not any("Burns Harbor" in row[-1] for row in ports),
        "Unmapped port or proxy",
    )
    districts, _ = crosswalk(folder)
    check(districts["39"] == "Chicago, IL", "Wrong proxy")
    _, data = geography(folder, "all_district", "2023", districts, False)
    core = {p[:2] for p in PORTS}
    result = {}
    dates = [t for t in DATES if t // 100 == 2025]
    for key, area in [("us", districts), ("four", core), ("plus_chicago", core | {"39"})]:
        series = combine(data, area)
        if key == "us":
            options["wide_routes"] = allocation(wide, forms, suppliers, limits, series)
        panel = {}
        for c in (TR, DE, CN):
            entries = [series[t, c, CONS] for t in dates]
            panel[c] = {
                "annual": sum(entries),
                "with_requested_use": at_rate(dates, entries, requested),
                "with_reported_average": at_rate(dates, entries, reported),
                "requested_ppm": break_even(entries, requested),
                "rolling_request": windows(series, c, requested),
            }
        result[key] = panel
    return {
        "other_applications": options,
        "steel_filings": 461,
        "line_in_2024": len(forms),
        "pairs": len(joined),
        "annual_scale": requested,
        "reported_average_scale": reported,
        "fits_both_dimensions_coil_then_sheet": catalog(folder, joined),
        "food_can_volume_pct": buyer(folder),
        "china_survey": china_width(doc, observed),
        "consumption_entries": result,
    }
