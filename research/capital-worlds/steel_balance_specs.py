"""Link the eight litigated tin mill requests to public filings. Never infer receipts."""

import csv
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from io import TextIOWrapper
from itertools import chain, product
from zipfile import ZipFile

from steel_balance_census import PLATE_CODE
from steel_balance_milwaukee import milwaukee
from steel_balance_sources import number, pages, require
from steel_balance_users import filing_dates
from trade_forecast_data import check

BUYER = "Seneca Foods Corporation"
PLATE, FREE = PLATE_CODE, "7210500020"


def rows(z, name, fields, *, ids=None, positions=0, buyer=BUYER):
    """Find quoted leading keys, then parse only the requested records strictly.

    Unrelated filings contain embedded newlines and some do not parse to a
    fixed CSV width. No global denominator or silent filtering of the chosen
    business. Allow trailing tabs in the company field or use the specified ID.
    """
    filename = name + ".txt"
    check(z.namelist().count(filename) == 1, "Missing or duplicate table")
    if ids is None:
        check(name == "ExclusionRequests", "Expected buyer request table")
        start = re.compile(r'^"[0-9]+","' + re.escape(buyer) + r'\t*","Steel",').match
    elif positions == 3:
        start = re.compile(r'^"[0-9]+","(?:[^"]|"")*","Steel","([0-9]+)"(?=,|\r?$)').match
    else:
        start = re.compile(r'^"([0-9]+)",').match
    with z.open(filename) as f, TextIOWrapper(f, encoding="utf-16", newline="") as t:
        header = next(csv.reader([next(t)]))
        if ids is None:
            check(header[:3] == ["ERId", "Company", "Product"], "Buyer columns moved")
        elif positions == 3:
            check(header[1:4] == ["Company", "Product", "ERID"], "Case columns moved")
        else:
            check(header[0] in ("ERID", "OFID"), "Unexpected ID field")
        check(all(header.count(k) == 1 for k in fields), "Missing or repeated column")
        for line in t:
            match = start(line)
            if not match or (ids is not None and match[1] not in ids):
                continue
            row = next(csv.reader(chain((line,), t), strict=True))
            check(len(row) == len(header), "Bad filing row")
            if ids is not None:
                check(row[positions] == match[1], "Unmatched leading key")
            yield {field: row[header.index(field)] for field in fields}


def by_id(records, key, expected):
    result = {}
    for row in records:
        i = row[key]
        check(i in expected and i not in result, "Unmatched or repeated request")
        result[i] = row
    check(result.keys() == expected, "Missing request")
    return result


def sizes(records, ids):
    bounds = {i: {} for i in ids}
    for r in records:
        key = r["_key"]
        if key not in ("Thickness", "Width"):
            continue
        item = bounds[r["ERID"]]
        a, b = (Decimal(r["_value_" + x]) for x in ("min", "max"))
        check(key not in item and 0 < a <= b, "Incomplete or repeated dimensions")
        item[key] = (a, b)
    check(all(len(b) == 2 for b in bounds.values()), "Missing dimension")
    return bounds


@dataclass(frozen=True)
class Request:
    origin: str
    kg: int
    hts: str
    laminate: bool
    width: tuple
    thickness: tuple
    filed: date
    tensile: str


def eligible(chinese, alternative, rule):
    """Potential overlap at manufacture. No stock, approval or delivery implied."""
    check(
        rule in ("any", "coating", "slit", "overlap", "finish", "equal"),
        "Unknown specification rule",
    )
    if rule == "any":
        return True
    if chinese.hts != alternative.hts:
        return False
    if rule == "coating":
        return True
    a, b = chinese, alternative

    def overlap(x, y):
        return x[0] <= y[1] and y[0] <= x[1]

    if not overlap(a.thickness, b.thickness):
        return False
    if rule == "slit":
        return a.width[0] <= b.width[1]
    if not overlap(a.width, b.width):
        return False
    if rule == "overlap":
        return True
    if a.laminate != b.laminate:
        return False
    if rule == "finish":
        return True
    return a.width == b.width and a.thickness == b.thickness and a.tensile == b.tensile


def match(requests, rule, *, as_filed=False):
    """Maximum kg that can be paired once, even if every other request were spare.

    Enumerate source-side subsets of the three Chinese requests. To avoid an
    infinite cut arc all neighbors of that subset must also be on its side.
    Charge all other Chinese kg plus the neighbors' kg. Minimum cut = max flow.
    """
    left = [x for x in requests if x.origin == "China"]
    right = [x for x in requests if x.origin != "China"]
    check(left and right and len(left) <= 10, "Expected a small two-sided comparison")
    links = [
        {
            j
            for j, y in enumerate(right)
            if (not as_filed or y.filed <= x.filed) and eligible(x, y, rule)
        }
        for x in left
    ]

    def cut(side):
        charge = sum(r.kg for r, active in zip(left, side, strict=True) if not active)
        used = set().union(*(s for s, active in zip(links, side, strict=True) if active))
        return charge + sum(right[j].kg for j in used)

    return min(map(cut, product((False, True), repeat=len(left))))


ER = "ExclusionExplanation_"
OF = "ProductAvailabilityByReqOrg_"
FIELDS = (
    "ERId",
    "Ports",
    ER + "ShipmentQtyEstimate",
    "Company",
    "HTSUSCode",
    "TotalRequestedAnnualExclusionQuantity",
    "ProductDescription_Description",
    "AdditionalDetails_CommercialNames",
    "ProductProcessing_Coating_CoatingProduct",
    "Created",
    "PublicStatus",
    "ProductAvailability_DomesticManufacturer",
    "ProductAvailability_SubstituteManufacturer",
    ER + "AvgAnnualConsumption",
    ER + "DeliveryEstimate",
    ER + "ShipmentDaysEstimate",
    ER + "ManufactureEstimate",
    ER + "Explanation",
    ER + "PercentageNotAvailable",
)
TIMES = (
    OF + "DaysRequiredToManufacture",
    OF + "DaysRequiredToManufactureFromBindingPurchase",
    OF + "DaysToDeliver",
)
OBJECTION = (
    "OFId",
    "ERID",
    "Company",
    "HTSUSCode_From_JSON",
    "AnnualExclusionQuantityRequested",
    OF + "PctManugactureByReqOrg",
    OF + "OrgSoldPreviously",
    *TIMES,
)
LIMITS = ("_key", "_value_min", "_value_max")


def filings(z, dates):
    selected = list(rows(z, "ExclusionRequests", FIELDS))
    ids = {r["ERId"] for r in selected}
    check(
        set(dates) <= ids and len(dates) == 8 and len(ids) == 25, "Missing court or buyer filings"
    )
    forms = by_id(selected, "ERId", ids)
    sources = by_id(
        rows(
            z,
            "ERSourceCountries",
            ("ERID", "OriginCountry", "ExclusionQty", "ExportCountry", "Manufacturer"),
            ids=ids,
        ),
        "ERID",
        ids,
    )
    check(
        Counter(
            (s["OriginCountry"], s["Manufacturer"])
            for i, s in sources.items()
            if forms[i]["HTSUSCode"] == PLATE
        )
        == {
            ("Turkey", "Toyo"): 4,
            ("China", "Shougang Jingtang Steel"): 1,
            ("China", "Shougang"): 1,
        },
        "Different named manufacturers in earlier tinplate requests",
    )
    sizes_by_request = sizes(rows(z, "ERProductDimensions", ("ERID", *LIMITS), ids=ids), ids)
    strength = by_id(
        (
            r
            for r in rows(z, "ERProductStrength", ("ERID", *LIMITS), ids=ids)
            if r["_key"] == "TensileStrength"
        ),
        "ERID",
        ids,
    )
    requests = {}
    for i, r in forms.items():
        quantity = number(r["TotalRequestedAnnualExclusionQuantity"])
        hts = r["HTSUSCode"]
        check(
            quantity > 0 and quantity == number(sources[i]["ExclusionQty"]),
            "Different requested kg",
        )
        check(hts in (PLATE, FREE) and r["Company"] == BUYER, "Buyer scope changed")
        if hts == PLATE:
            check(
                sources[i]["OriginCountry"] == sources[i]["ExportCountry"], "Check export country"
            )
            require(r["ProductDescription_Description"], "58#", "0.16205", "DR8.5")
            require(r["AdditionalDetails_CommercialNames"], "Double reduced")
        requests[i] = Request(
            sources[i]["OriginCountry"],
            quantity,
            hts,
            r["ProductProcessing_Coating_CoatingProduct"] == "Extruded Laminate",
            sizes_by_request[i]["Width"],
            sizes_by_request[i]["Thickness"],
            dates.get(i, date.fromisoformat(r["Created"][:10])),
            strength[i]["_value_min"],
        )
    check(
        {i for i, r in requests.items() if r.origin == "China"} <= set(dates), "New buyer exposure"
    )
    objections = by_id(
        rows(z, "ObjectionFilings", OBJECTION, ids=dates, positions=3), "ERID", set(dates)
    )
    return requests, forms, objections


def respondent_comparison(forms, objections, dates):
    days = Counter()
    disclosure = Counter()
    for i, o in objections.items():
        r = forms[i]
        check(
            o["Company"] == "United States Steel Corporation"
            and r["HTSUSCode"] == o["HTSUSCode_From_JSON"]
            and r["TotalRequestedAnnualExclusionQuantity"] == o["AnnualExclusionQuantityRequested"],
            "Objection record does not match request",
        )
        check(
            r[ER + "Explanation"] == "Insufficient U.S. Availability"
            and r["ProductAvailability_DomesticManufacturer"] == "Yes"
            and r["ProductAvailability_SubstituteManufacturer"] == "No"
            and r[ER + "PercentageNotAvailable"] == o[OF + "PctManugactureByReqOrg"] == "100"
            and r["PublicStatus"] == "Denied",
            "Revisit competing claims",
        )
        check(o[OF + "OrgSoldPreviously"] in {"Yes", "No"}, "Unknown prior dealings")
        disclosure["seller_attempt_or_sale_yes"] += o[OF + "OrgSoldPreviously"] == "Yes"
        disclosure["zero_filled_time_cells"] += sum(o[k] == "0" * 13 for k in TIMES)
        disclosure["created_date_not_court_date"] += r["Created"][:10] != dates[i].isoformat()
        delivery, factory, transit = (
            number(r[ER + k])
            for k in ("DeliveryEstimate", "ManufactureEstimate", "ShipmentDaysEstimate")
        )
        days[delivery, factory, transit] += 1
    check(
        disclosure["zero_filled_time_cells"] == 3 * len(objections), "Inspect disclosed mill times"
    )
    consumption = {number(forms[i][ER + "AvgAnnualConsumption"]) for i in objections}
    check(len(consumption) == 1, "Revisit repeated historical reference")
    return {
        **disclosure,
        "repeated_consumption_kg": consumption.pop(),
        "days_delivery_manufacturing_shipping_and_count": [
            [*k, v] for k, v in sorted(days.items())
        ],
    }


def snapshot(folder, requests, dates):
    """Shared source data at an earlier processing stage, not independent evidence."""
    with ZipFile(folder / "quant232.zip") as z, z.open("merged_steel_final.csv") as f:
        data = csv.DictReader(TextIOWrapper(f, encoding="latin1", newline=""))
        records = by_id(
            (r for r in data if r["ID"] in dates),
            "ID",
            {i for i, d in dates.items() if d.year == 2021},
        )
    for i, r in records.items():
        q = requests[i]
        check(
            r["Company"] == BUYER
            and r["HTS"] == q.hts
            and r["Origin_1"] == q.origin.upper()
            and number(r["Total_Amount"]) == number(r["Quantity_1"]) == q.kg
            and r["Pending"] == "1"
            and r["Received_Date"] == "10/21/2021",
            "Changed earlier snapshot",
        )
    return {"pending_requests_matched": len(records), "kg": sum(requests[i].kg for i in records)}


def compare(z, objectors):
    reasons = [
        "RebuttalReason_" + s
        for s in ("ManufacturingTime", "AvailableQuantity", "DeliveryTime", "Quality")
    ]
    rebuttals = by_id(
        rows(
            z,
            "ObjectionRebuttals",
            ("ERID", "OFID", "Company", "CaseInformation_SubstituteOrIdenticalProduct", *reasons),
            ids=objectors,
            positions=3,
        ),
        "ERID",
        set(objectors),
    )
    for i, r in rebuttals.items():
        check(
            r["OFID"] == objectors[i]["OFId"]
            and r["Company"] == BUYER
            and r["CaseInformation_SubstituteOrIdenticalProduct"] == "Identical Product"
            and [r[k] for k in reasons] == ["Yes", "Yes", "Yes", "No"],
            "Check rebuttal or scope",
        )
    return len(rebuttals)


def pairings(case, other):
    group = list(case) + list(other)
    return {
        "all_kg_by_rule": {
            r: match(group, r) for r in ("any", "coating", "slit", "overlap", "finish", "equal")
        },
        "filed_by_chinese_request_kg_by_rule": {
            r: match(group, r, as_filed=True) for r in ("overlap", "finish", "equal")
        },
    }


def mill_options(z, requests, objectors):
    """List each plant once per filing and keep future alternatives separate."""
    ids = {r["OFId"]: i for i, r in objectors.items()}
    check(len(ids) == len(objectors), "Repeated objection ID")
    filed = sizes(
        (
            {"ERID": ids[r["OFID"]], **r}
            for r in rows(z, "OFProductDimensions", ("OFID", *LIMITS), ids=ids)
        ),
        objectors,
    )
    current = {i: set() for i in objectors}
    possible = {i: set() for i in objectors}
    for suffix, d in (("ManufacturingLocations", current), ("ProductionLocations", possible)):
        fields = ("OFID", "City", "State", "CurrentProductionCapacity", "PlantUtilization")
        if d is possible:
            fields += ("Days",)
        for item in rows(z, "OFReasonForObjection_" + suffix, fields, ids=ids):
            i = ids[item["OFID"]]
            plant = (item["City"].strip(), item["State"].strip())
            check(
                plant not in d[i]
                and item["CurrentProductionCapacity"]
                == item["PlantUtilization"]
                == item.get("Days", "")
                == "",
                "Revisit plant limits",
            )
            d[i].add(plant)
    portage = ("Portage", "Indiana")
    gary = ("Gary", "Indiana")
    upi = ("Pittsburg", "California")
    for i in objectors:
        r = requests[i]
        check(
            filed[i] == {"Width": r.width, "Thickness": r.thickness},
            "Different objector dimensions",
        )
        check(
            current[i] == ({portage, gary} if r.hts == PLATE else {portage})
            and possible[i] == (set() if r.hts == PLATE else {upi}),
            "Changed location list",
        )
    return {
        "manufacturing_links": sum(map(len, current.values())),
        "possible_future_links": sum(map(len, possible.values())),
        "requests_by_manufacturing_location": dict(
            Counter(c for group in current.values() for c, _ in group)
        ),
        "capacity_and_utilization_both_blank": sum(
            len(v) for d in (current, possible) for v in d.values()
        ),
    }


def timing_vs_gary(case, forms):
    """Compare hypothetical deadlines with Dec 2022. No assumed delivery date."""

    def relative_to_month(d):
        return "before" if d < (2022, 12) else "same_month" if d == (2022, 12) else "after"

    result = {}
    for days in ("delivery_only", "delivery_plus_shipping"):
        kg = Counter()
        for i, r in case.items():
            if r.hts != PLATE:
                continue
            n = number(forms[i][ER + "DeliveryEstimate"])
            if days == "delivery_plus_shipping":
                n += number(forms[i][ER + "ShipmentDaysEstimate"])
            end = r.filed + timedelta(days=n)
            kg[relative_to_month((end.year, end.month))] += r.kg
        result[days] = {k: kg[k] for k in ("before", "same_month", "after")}
    return result


def study(folder):
    guide = pages(folder / "bisuser.pdf")
    require(guide(24), "unit of measurement is in millimeters")
    require(guide(27), "Total Requested Annual Exclusion Quantity in kilograms")
    require(guide(42), "not the same as the average annual consumption")
    require(guide(48), "attempt to purchase or sell the product")
    require(guide(63), "manufacturing time, quality, available quantity, and delivery time")
    ruling = pages(folder / "sen24cit.pdf")
    require(ruling(7), "BPI reflecting an estimate of how long")
    require(ruling(14), "100 percent of requested demand")
    require(ruling(22), "2[.]d and 2[.]f", "double-count")
    require(ruling(24), "120 (for TFS) and 270 (for ETP)")
    require(
        pages(folder / "steel24.pdf")(18),
        "In December 2022",
        "majority of tin operations",
        "indefinitely idled in December 2023",
    )
    require(
        pages(folder / "pub5507.pdf")(145),
        "Midwest (Portage, Indiana)",
        "USS-UPI (Pittsburg, California)",
        "operates only two TCCSS production lines",
    )
    dates = filing_dates(pages(folder / "sen23cit.pdf")(7))
    with ZipFile(folder / "bis.zip") as z:
        all_forms, forms, objectors = filings(z, dates)
        disputes = compare(z, objectors)
        locations = mill_options(z, all_forms, objectors)

    case = [all_forms[i] for i in dates]
    other = [v for i, v in all_forms.items() if i not in dates]
    origins = Counter()
    for r in case:
        origins[r.origin] += r.kg
    plates = [i for i in dates if all_forms[i].hts == PLATE]
    require(pages(folder / "nist.pdf")(11), "1 mil = 0.001 0.025 4 25.4")
    check(all(all_forms[i].width[1] < 41 * Decimal("25.4") for i in plates), "Verify width")
    coil = [i for i in plates if "coil" in forms[i]["AdditionalDetails_CommercialNames"].lower()]
    alternatives = [
        v
        for v in other
        if any(x.origin == "China" and x.hts == FREE and eligible(x, v, "overlap") for x in case)
    ]
    return {
        "port_check_kg": milwaukee(folder, all_forms, forms, dates),
        "buyer_records": len(forms),
        "outside_court_status": dict(
            Counter(v["PublicStatus"] for i, v in forms.items() if i not in dates)
        ),
        "court_count": len(case),
        "court_kg": sum(origins.values()),
        "court_kg_by_origin": dict(origins),
        "double_reduced_58": {
            "requests": len(plates),
            "kg": sum(all_forms[i].kg for i in plates),
            "coil_named": len(coil),
            "coil_named_kg": sum(all_forms[i].kg for i in coil),
        },
        "disputes_time_and_quantity_without_quality_challenge": disputes,
        "mill_claims": locations,
        "tinplate_kg_windows_vs_december_2022": timing_vs_gary(
            {i: all_forms[i] for i in dates}, forms
        ),
        "responses": respondent_comparison(forms, objectors, dates),
        "early_snapshot": snapshot(folder, all_forms, dates),
        "court_pairing": pairings(case, []),
        "all_buyer_pairing": pairings(case, other),
        "additional_chromium_dimension_matches": len(alternatives),
        "of_which_laminated": sum(x.laminate for x in alternatives),
    }
