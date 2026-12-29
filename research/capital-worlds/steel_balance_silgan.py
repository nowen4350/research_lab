"""Silgan's disputed availability of drawn and ironed tinplate. No entry assigned to a buyer."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from zipfile import ZipFile

from steel_balance_census import CN
from steel_balance_deadline import DE, FS, GB, NL, annual_test, deadline, panel
from steel_balance_routes import PORTS, routes
from steel_balance_sources import number, pages, require
from steel_balance_specs import (
    ER,
    FIELDS,
    LIMITS,
    OBJECTION,
    OF,
    PLATE,
    TIMES,
    by_id,
    rows,
    sizes,
)
from trade_forecast_data import check

NAME = "Silgan Containers Manufacturing Corporation"
MILL = "United States Steel Corporation"
CLIFFS = "Cleveland-Cliffs Steel Inc."
QTY = "TotalRequestedAnnualExclusionQuantity"
DESC = "ProductDescription_Description"
COAT = "ProductProcessing_Coating_"
WHY = "ProductAvailability_"
QUAL = "RebofOF_Quality_Comments"
AVAIL = "RebofOF_AvailableQuantity_Comments"
REASONS = tuple(
    "RebuttalReason_" + s
    for s in ("ManufacturingTime", "Quality", "AvailableQuantity", "DeliveryTime")
)


def day(r, key="Created"):
    return date.fromisoformat(r[key][:10])


def span(rs, key="Created"):
    dates = [day(r, key) for r in rs]
    return [min(dates).isoformat(), max(dates).isoformat()]


@dataclass(frozen=True)
class Filing:
    kg: int
    average: int
    width: tuple
    gauge: tuple
    coating: tuple
    strength: tuple
    description: str
    routes: tuple

    @property
    def origins(self):
        return tuple(sorted({origin for origin, _, _ in self.routes}))

    @property
    def dwi(self):
        return "drawn and wall ironed" in self.description

    def profile(self, rule):
        """Nested business, coating and strength controls. Preserve blank fields."""
        base = (self.kg, self.average, self.dwi, self.width, self.gauge)
        if rule == "geometry":
            return base
        check(rule in ("coating", "strength") and self.coating, "Unknown rule or missing coating")
        if rule == "coating":
            return (*base, self.coating)
        return (*base, self.coating, self.strength)


def requests(z):
    fields = (
        *FIELDS,
        "PublishDate",
        "Ports",
        ER + "ShipmentQtyEstimate",
        WHY + "ManufacturerComments",
        WHY + "QualificationComments",
        COAT + "CoatingWeight_Minimum",
        COAT + "CoatingWeight_Maximum",
    )
    found = list(rows(z, "ExclusionRequests", fields, buyer=NAME))
    check(
        len(found) == len({r["ERId"] for r in found}) == 425
        and all(r["Company"].rstrip("\t") == NAME for r in found),
        "Silgan name or coverage",
    )
    all_plate = {r["ERId"]: r for r in found if r["HTSUSCode"] == PLATE}
    forms = {i: r for i, r in all_plate.items() if day(r).year in (2023, 2024)}
    routes = defaultdict(list)
    for r in rows(
        z,
        "ERSourceCountries",
        ("ERID", "OriginCountry", "ExportCountry", "ExclusionQty"),
        ids=all_plate,
    ):
        routes[r["ERID"]].append(
            (r["OriginCountry"], r["ExportCountry"], number(r["ExclusionQty"]))
        )
    check(routes.keys() == all_plate.keys() and len(all_plate) == 357, "Missing Silgan origins")
    chinese = [i for i, g in routes.items() if any(a == CN for a, _, _ in g)]
    check(len(chinese) == 1 and chinese[0] in forms, "Expected one Chinese tinplate request")
    dim = sizes(rows(z, "ERProductDimensions", ("ERID", *LIMITS), ids=forms), forms)
    strengths = defaultdict(list)
    for r in rows(z, "ERProductStrength", ("ERID", *LIMITS), ids=forms):
        strengths[r["ERID"]].append(tuple(r[k] for k in LIMITS))
    items = {}
    for i, r in forms.items():
        c = r[COAT + "CoatingProduct"]
        weights = (
            tuple(Decimal(r[COAT + "CoatingWeight_" + a]) for a in ("Minimum", "Maximum"))
            if c
            else ()
        )
        check(
            (not c or (c == "ETP" and 0 < weights[0] <= weights[1])) and len(strengths[i]) == 3,
            "Coating or strength fields",
        )
        v = Filing(
            number(r[QTY]),
            number(r[ER + "AvgAnnualConsumption"]),
            dim[i]["Width"],
            dim[i]["Thickness"],
            weights,
            tuple(sorted(strengths[i])),
            r[DESC],
            tuple(sorted(routes[i])),
        )
        check(
            v.kg > 0
            and v.width[0] >= 600
            and v.gauge[1] < Decimal("0.5")
            and v.dwi != v.description.startswith("Double reduced"),
            "Check product",
        )
        items[i] = v
    return (
        forms,
        items,
        chinese[0],
        {
            "steel": len(found),
            "heading": len(all_plate),
            "with_China_origin": len(chinese),
            "created_in_2023_24": len(items),
        },
    )


def objections(z, items, first, second, contested):
    """Check both join directions, active-site fields and the exchanged statements."""
    ids = first | second | contested
    fields = (*OBJECTION, "Created", OF + "Comments")
    filings = by_id(rows(z, "ObjectionFilings", fields, ids=items, positions=3), "ERID", ids)
    link = {v["OFId"]: i for i, v in filings.items()}
    check(len(link) == len(ids), "Reused filing id")
    loc = by_id(
        rows(
            z,
            "OFReasonForObjection_ManufacturingLocations",
            ("OFID", "City", "State", "CurrentProductionCapacity", "PlantUtilization"),
            ids=link,
        ),
        "OFID",
        link.keys(),
    )
    widths = sizes(
        (
            {"ERID": link[r["OFID"]], **r}
            for r in rows(z, "OFProductDimensions", ("OFID", *LIMITS), ids=link)
        ),
        ids,
    )
    for i, r in filings.items():
        p = loc[r["OFId"]]
        mill, city = (MILL, "Portage") if i in contested else (CLIFFS, "Weirton")
        check(
            r["Company"] == mill
            and p["City"].strip() == city
            and p["CurrentProductionCapacity"] == p["PlantUtilization"] == ""
            and r["HTSUSCode_From_JSON"] == PLATE
            and number(r["AnnualExclusionQuantityRequested"]) == items[i].kg
            and widths[i] == dict(Width=items[i].width, Thickness=items[i].gauge),
            "Check mill, capacity or quantity",
        )
        if i not in contested:
            check(
                r[OF + "PctManugactureByReqOrg"] == "100"
                and r[OF + "OrgSoldPreviously"] == "No"
                and all(number(r[x]) == 0 for x in TIMES),
                "2023 objection fields",
            )
            require(r[OF + "Comments"], "proprietary information")
    cols = (
        "ERID",
        "OFID",
        "ORID",
        "Company",
        "Created",
        QUAL,
        AVAIL,
        "RebofOF_ManufacturingTime_Comments",
    )

    def replies(table, extra=()):
        return by_id(
            rows(z, table, (*cols, *extra), ids=items, positions=3), "ERID", second | contested
        )

    rebut = replies("ObjectionRebuttals", REASONS)
    final = replies("Surrebuttals", ("RebofOF_DeliveryTime_Comments",))
    for i, r in rebut.items():
        s = final[i]
        check(
            r["Company"] == NAME
            and s["Company"] == filings[i]["Company"]
            and s["OFID"] == r["OFID"] == filings[i]["OFId"]
            and r["ORID"] == s["ORID"]
            and day(filings[i]) <= day(r) <= day(s),
            "Response chain",
        )
        if i in second:
            check(all(r[k] == "Yes" for k in REASONS), "Rebuttal categories")
            if items[i].dwi:
                require(r[QUAL], "wider than 39 inches", "greater than 41 inches")
                require(s[QUAL], "difference in width", "qualification", "greater than 40 inches")
            else:
                require(r[AVAIL], "DR 8.5", "qualification efforts still failed")
    return filings, rebut, final


def repeated(left, right, key):
    """Multiset intersection. The first component of every key is annual kg."""

    def counts(group):
        return Counter(key(x) for x in group)

    pairs = counts(left) & counts(right)
    return {"requests": sum(pairs.values()), "kg": sum(k[0] * n for k, n in pairs.items())}


def paired_scenarios(left, right, available):
    size = sum(v.kg for v in [*left, *right])
    out = {}
    for rule in ("geometry", "coating", "strength"):
        r = repeated(left, right, lambda x, level=rule: x.profile(level))
        need = size - r["kg"]
        out[rule] = dict(
            paired=r, if_each_pair_counts_once=need, June_year_entries_less_need=available - need
        )
    return out


def earlier(forms, items, first, second, imports):
    check(
        all(
            forms[i]["PublicStatus"] == ("Denied" if i in first else "Granted")
            and forms[i][ER + "Explanation"] == "No U.S. Production"
            and forms[i][ER + "PercentageNotAvailable"] == "100"
            for i in first | second
        ),
        "Status change",
    )
    june = {i for i in second if day(forms[i]).month == 6}
    check(
        all(items[i].origins == FS for i in second - june) and len(second - june) == 3,
        "May filings",
    )
    one = [items[i] for i in first]
    two = [items[i] for i in june]
    de = [x for x in two if x.origins == (DE,)]
    nl = [x for x in two if x.origins == (NL,)]
    check(
        len(two) == len(de) + len(nl) == 61
        and Counter(x.description for x in one) == Counter(x.description for x in two),
        "Unmatched product description",
    )
    check(
        all(x.routes == ((DE, DE, x.kg),) for x in de)
        and all(
            tuple(b for a, b, n in x.routes) == ("Belgium", NL) and x.routes[0][2] == x.routes[1][2]
            for x in nl
        ),
        "Country of origin and shipping options",
    )
    good = [x for x in nl if x.routes[0][2] == x.kg]

    def broad(x):
        return x.kg, x.width, x.description, tuple((a, n) for a, _, n in x.routes)

    def amount(group):
        return sum(x.kg for x in group)

    def cap(n):
        pool = [x for x in two if x.width[0] > Decimal("25.4") * n]
        return dict(requests=len(pool), kg=amount(pool))

    check(all(x.dwi == (x.width[0] > 1016) for x in two), "Application control")
    entry = imports["German_Dutch"]["from_June_2023"]
    return dict(
        first_created=span(forms[i] for i in first),
        second_created=span(forms[i] for i in second),
        June_published=span((forms[i] for i in june), "PublishDate"),
        denied=len(first),
        granted=len(second),
        all_objected=len(first | second),
        rebuttals=len(second),
        May_outside_repeat_kg=amount(items[i] for i in second - june),
        first_requested=amount(one),
        June_requested=amount(two),
        between_rounds_width=repeated(one, two, broad),
        between_rounds_width_gauge=repeated(one, two, lambda x: (*broad(x), x.gauge)),
        June_DWI=cap(40),
        June_other_kg=amount(x for x in two if not x.dwi),
        June_min_width_over_inches={str(n): cap(n) for n in [38, 39, 40, 41, 42, 45]},
        Germany={
            "requests": len(de),
            "annual": amount(de),
            "sum_of_average_fields": sum(x.average for x in de),
        },
        Netherlands={
            "requests": len(nl),
            "annual": amount(nl),
            "sum_of_average_fields": sum(x.average for x in nl),
            "inconsistent_source_kg": len(nl) - len(good),
            "annual_removed_if_excluded": amount(nl) - amount(good),
        },
        zero_average=sum(x.average == 0 for x in two),
        June_year_pct_max_all_additive=round(100 * entry / amount(two), 3),
        between_origins=paired_scenarios(de, nl, entry),
        excluding_inconsistent=paired_scenarios(de, good, entry),
    )


def disputed(forms, items, china, later, records, monthly):
    filings, rebut, final = records
    a = items[china]
    f = forms[china]
    cases = {i for i in later if items[i].profile("coating") == a.profile("coating")}
    exact = {i for i in cases if items[i].profile("strength") == a.profile("strength")}
    awards = {i for i in cases if forms[i]["PublicStatus"] == "Granted"}
    close = {i for i in later if items[i].average == a.average and items[i].dwi}
    check(
        len(cases) == 6
        and len(close) == 7
        and cases < close
        and len(awards) == 3
        and {items[i].origins for i in awards} == {(GB,), (DE,), (NL,)}
        and {items[i].origins for i in exact} == {(CN,), FS}
        and len(exact) == 2
        and all(forms[i]["PublicStatus"] == "Denied" for i in close - awards)
        and all(items[i].description == a.description for i in cases),
        "Alternative origin sets",
    )
    check(
        all(z == a.kg for i in cases for _, _, z in items[i].routes)
        and all(
            forms[i][WHY + "DomesticManufacturer"] == "Yes"
            and forms[i][ER + "Explanation"] == "No U.S. Production"
            for i in cases
        ),
        "Request or route distinction",
    )
    require(f[WHY + "ManufacturerComments"], "UPI supplied 100%", "additional orders")
    require(f[WHY + "QualificationComments"], "phase 1 trial", "second phase", "ceasing operations")
    times = [
        number(f[ER + k])
        for k in ("ManufactureEstimate", "ShipmentDaysEstimate", "DeliveryEstimate")
    ]
    make, ship, days = times
    check(make + ship == days == 120, "Do not add shipping to the combined lead time")
    for i in exact:
        mill, buyer, answer = filings[i], rebut[i], final[i]
        check(
            day(forms[i]) == day(f)
            and forms[i]["Ports"] == f["Ports"]
            and f["Ports"] == ", ".join(PORTS[k] for k in ("2811", "2810", "2704", "2709", "2002"))
            and number(forms[i][ER + "ShipmentQtyEstimate"]) == 12
            and day(mill) == day(filings[china])
            and day(answer) == day(final[china])
            and mill[OF + "PctManugactureByReqOrg"] == "100"
            and number(forms[i][ER + "DeliveryEstimate"]) == days,
            "Simultaneous request and response dates",
        )
        require(
            mill[OF + "Comments"],
            "prevent U. S. Steel from supplying additional",
            "120-day combined manufacturing and delivery",
            "100 percent of the requested quantity",
        )
        require(
            buyer["RebofOF_ManufacturingTime_Comments"], "restrictions", "monthly order volumes"
        )
        require(
            answer[AVAIL],
            "finalized after submission",
            "beyond 120 days",
            "agreed to 100 percent",
            "did not include any DWI ETP",
        )
        require(answer["RebofOF_DeliveryTime_Comments"], "non-contract or spot", "beyond 120 days")
    (taiwan,) = [i for i in cases if items[i].origins == ("Taiwan",)]
    require(final[taiwan][AVAIL], "available capacity to immediately supply")
    out = dict(
        annual_quantity=a.kg,
        same_annual_same_average=len(cases),
        if_add_all_six=sum(items[i].kg for i in cases),
        same_average_including_other_gauge=len(close),
        granted_among_six=len(awards),
        matching_recorded_strength=len(exact),
        granted_matching_recorded_strength=len(exact & awards),
        ETP_2024_grants=sum(forms[i]["PublicStatus"] == "Granted" for i in later),
        ETP_2024_denials=sum(forms[i]["PublicStatus"] == "Denied" for i in later),
        manufacturer_ship_combined_days=times,
        created=day(f).isoformat(),
        posted=day(f, "PublishDate").isoformat(),
        objection=day(filings[china]).isoformat(),
        rebuttal=day(rebut[china]).isoformat(),
        mill_response=day(final[china]).isoformat(),
        width_mm=[int(v) for v in a.width],
        thickness_mm=[str(v) for v in a.gauge],
    )
    out["stress"] = deadline(monthly, day(f), day(final[china]), days, make, a.kg)
    return out


def verify_sources(folder):
    guide = pages(folder / "bisuser.pdf")
    require(guide(26), "annual quantity to be supplied in kilograms")
    require(guide(27), "country of origin, country of export", "should match the amount")
    require(guide(42), "not the same as the average annual consumption")
    require(guide(43), "less than 8 weeks")
    require(guide(48), "attempt to purchase or sell the product", "last two years")
    require(
        pages(folder / "gao232wa.pdf")(14),
        "9 percent of the total approved quantity for steel",
        "March 2018 through September 2021",
        "as of November 2021",
    )
    annual = pages(folder / "sil25.pdf")
    require(
        annual(15),
        "height of which is greater than the diameter",
        "steel two-piece cans",
        "drawing and ironing process",
    )
    require(annual(17), "metal containers in North America and Europe")
    require(annual(44), "higher unit volumes of approximately three percent", "pet food markets")
    require(
        pages(folder / "sil25q1.pdf")(2),
        "Metal containers volume increased 4%",
        "higher volumes for pet food and soup markets",
        "smaller cans",
    )
    require(
        pages(folder / "cmi.pdf")(105),
        "Cleveland Cliffs can only produce DWI with a maximum width of 38 inches",
    )
    require(pages(folder / "pub5492.pdf")(61), "only domestic source", "including D&I TMPs")
    survey = pages(folder / "pub5745.pdf")
    require(survey(100), "limited to two categories", "in other tinplate", "in other TFS")
    for n in (207, 208):
        require(survey(n), "Tin plate: D&I", 'Less than 39" Quantity *** *** *** *** ***')


def silgan(folder):
    verify_sources(folder)
    monthly, checks = panel(folder)
    with ZipFile(folder / "bis.zip") as z:
        forms, items, china, scope = requests(z)
        first = {i for i, r in forms.items() if day(r) < date(2023, 5, 1)}
        second = {i for i, r in forms.items() if day(r).year == 2023} - first
        later = items.keys() - first - second
        contested = {
            i
            for i in later
            if items[i].profile("coating") == items[china].profile("coating")
            and items[i].origins not in ((DE,), (NL,))
        }
        check(
            (len(first), len(second), len(later), len(contested)) == (61, 64, 71, 4), "Study groups"
        )
        filings, rebut, final = objections(z, items, first, second, contested)

    imports = annual_test(monthly)
    case = disputed(forms, items, china, later, (filings, rebut, final), monthly)
    return dict(
        scope=scope,
        trade_checks=checks,
        China_2024=case,
        routes=routes(folder, monthly, case, forms[china]),
        Weirton_2023=earlier(forms, items, first, second, imports),
        entries=imports,
    )
