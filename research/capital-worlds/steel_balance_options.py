"""Stress-test the interpretation of Crown's applications using its comparison grades."""

from collections import Counter, defaultdict
from decimal import Decimal as D
from itertools import combinations

from steel_balance_buffer import at_rate
from steel_balance_census import CONS, DATES
from steel_balance_sources import number, pages, require
from steel_balance_specs import ER, OBJECTION, OF, PLATE, rows
from trade_forecast_data import check

AMOUNT = "TotalRequestedAnnualExclusionQuantity"
USAGE = ER + "AvgAnnualConsumption"
DOMESTIC = "ProductAvailability_DomesticManufacturer"
COMMENTS = "ProductAvailability_ManufacturerComments"
DESC = "ProductDescription_Description"
COVER = OF + "PctManugactureByReqOrg"
COATING = tuple(
    "ProductProcessing_Coating_" + s
    for s in (
        "CoatingMethod",
        "CoatingComposition",
        "CoatingWeight_Minimum",
        "CoatingWeight_Maximum",
        "CoatingThickness_Minimum",
        "CoatingThickness_Maximum",
    )
)
FEATURES = ("Thickness", "Width", "TensileStrength", "YieldStrength", "Rockwell")


def reversal(forms, suppliers, limits, objections):
    """Require equality on read fields, including importer, quantity, coatings and ports."""
    candidates = []
    for i, j in combinations(objections, 2):
        if limits[i] != limits[j] or forms[i]["PublicStatus"] == forms[j]["PublicStatus"]:
            continue
        if any(
            forms[i][f] != forms[j][f]
            for f in forms[i]
            if f not in ("ERId", "Created", "PublishDate", "PublicStatus")
        ):
            continue

        def origins(k):
            return sorted(
                tuple(
                    r[f] for f in ("OriginCountry", "ExportCountry", "Manufacturer", "ExclusionQty")
                )
                for r in suppliers[k]
            )

        if origins(i) == origins(j):
            candidates.append(sorted((i, j), key=lambda k: forms[k]["Created"]))
    check(len(candidates) == 1, "Expected unique within-supplier reversal")
    i, j = candidates[0]
    a, b = forms[i], forms[j]
    check(
        a["Created"][:10] == "2024-05-30"
        and b["Created"][:10] == "2024-07-09"
        and suppliers[i][0]["OriginCountry"] == "Germany"
        and a["PublicStatus"] == "Granted"
        and b["PublicStatus"] == "Denied"
        and a[ER + "DeliveryEstimate"] == "160"
        and limits[i]["Width"] == ("897", "900"),
        "Changed pair",
    )
    for k, t, p in [(i, "2024-06-17", "0"), (j, "2024-08-08", "100")]:
        r = objections[k]
        check(r["Created"][:10] == t and r[COVER] == p, "Different mill response")
        require(r[OF + "Comments"], "short-term", "spot and new contract sales")
    require(objections[i][OF + "Comments"], "through at least June 2025")
    require(
        objections[j][OF + "Comments"], "160-day combined", "100 percent of the requested quantity"
    )
    return {
        "annual_each": number(a[AMOUNT]),
        "average_each": number(a[USAGE]),
        "lead_days": number(a[ER + "DeliveryEstimate"]),
        "coverage_pct": [number(objections[k][COVER]) for k in (i, j)],
    }


def comparison(z, folder, forms, suppliers, limits, all_forms):
    require(pages(folder / "bisuser.pdf")(46), "percentage of product that can be covered")
    objection = list(
        rows(
            z, "ObjectionFilings", (*OBJECTION, "Created", OF + "Comments"), ids=forms, positions=3
        )
    )
    objections = {r["ERID"]: r for r in objection}
    check(len(objections) == len(objection) == 32, "Missing or repeated objections")
    for i, r in objections.items():
        check(
            r["Company"] == "United States Steel Corporation"
            and r["HTSUSCode_From_JSON"] == PLATE
            and r["AnnualExclusionQuantityRequested"] == forms[i][AMOUNT]
            and r["Created"][:10] >= forms[i]["PublishDate"],
            "Different objector, chronology, code or quantity",
        )
    # Separate the Commission's below-39 and at-least-41 groups using whole
    # intervals. 39 and 41 inches are 990.6 and 1041.4 mm, respectively.
    narrow = {i for i, v in limits.items() if D(v["Width"][1]) < D("990.6")}
    wide = {i for i, v in limits.items() if D(v["Width"][0]) >= D("1041.4")}
    check(
        len(wide) == 20
        and narrow == objections.keys()
        and narrow | wide == forms.keys()
        and all(forms[i][DOMESTIC] == ("Yes" if i in narrow else "No") for i in forms),
        "Width, domestic production or objection comparison changed",
    )
    check(
        Counter((objections[i][COVER], forms[i]["PublicStatus"]) for i in narrow)
        == {("0", "Granted"): 18, ("100", "Denied"): 14},
        "Availability and status",
    )

    def width_range(ids):
        return [
            min(number(limits[i]["Width"][0]) for i in ids),
            max(number(limits[i]["Width"][1]) for i in ids),
        ]

    previous = {}
    for i in wide:
        r = forms[i]
        require(r[COMMENTS], "U.S. mills cannot meet Crown’s width")
        check(
            r["PublicStatus"] == "Granted"
            and r[ER + "DeliveryEstimate"] == "95"
            and r["ProductProcessing_Coating_CoatingProduct"] == "Tin"
            and tuple(r[f] for f in COATING)
            == ("Metallic Electro Deposited", "Sn", "1.7", "11.7", "0", "0"),
            "Grade comparison",
        )
        p = all_forms[r["PreviouslyGrantedER"]]
        check(p["PublicStatus"] == "Granted" and p["Created"] < r["Created"], "Earlier approval")
        previous[i] = p
    tr = [i for i in wide if any(s["OriginCountry"] == "Turkey" for s in suppliers[i])]
    check(len(tr) == 2 and len({previous[i]["ERId"] for i in tr}) == 1, "Shared earlier grant")
    require(previous[tr[0]][DESC], ".2923", ".3167")
    check(
        Counter(("DNI" in forms[i][COMMENTS], "DWI" in forms[i][COMMENTS]) for i in wide)
        == {(True, False): 10, (False, True): 10},
        "Check wording across suppliers",
    )
    counts = Counter((i in narrow, forms[i][ER + "DeliveryEstimate"]) for i in forms)
    return wide, {
        "narrow": len(narrow),
        "wide": len(wide),
        "narrow_width_mm": width_range(narrow),
        "wide_width_mm": width_range(wide),
        "narrow_at_95_days": counts[True, "95"],
        "wide_at_95_days": counts[False, "95"],
        "objections_narrow": len(narrow & objections.keys()),
        "objections_wide": len(wide & objections.keys()),
        "zero_coverage_and_granted": sum(r[COVER] == "0" for r in objection),
        "full_coverage_and_denied": sum(r[COVER] == "100" for r in objection),
        "previous_approval_different_text": sum(
            forms[i][DESC] != p[DESC] for i, p in previous.items()
        ),
        "repeated_narrow": reversal(forms, suppliers, limits, objections),
    }


def supplier_set(form, lines):
    check(lines and all(x["ExclusionQty"] == form[AMOUNT] for x in lines), "Route amount")
    return frozenset(r["OriginCountry"] for r in lines)


def deficit(supply, needs):
    """Exact minimum outside kg via cuts on the small set of supply groups.

    A subset is responsible for every demand that cannot be routed outside
    that subset. Its unavoidable deficit is demand less its own supply. The
    largest deficit is attainable by the max-flow min-cut theorem.
    """
    check(
        0 < len(supply) <= 10
        and min(supply.values()) >= 0
        and needs
        and all(amount > 0 and allowed and allowed <= supply.keys() for amount, allowed in needs),
        "Unmapped routes",
    )

    def bound(subset):
        return sum(q for q, allowed in needs if allowed <= subset) - sum(supply[k] for k in subset)

    return max(bound(set(side)) for r in range(len(supply) + 1) for side in combinations(supply, r))


def alternatives(wide, forms, suppliers, limits):
    """Pool two nominated origins only if their 2024 applications link them."""
    origin = {i: supplier_set(forms[i], suppliers[i]) for i in wide}
    groups = set(origin.values())
    check(
        len(groups) == 5 and all(a.isdisjoint(b) for a, b in combinations(groups, 2)),
        "Source blocks overlap",
    )
    check(len({forms[i]["Ports"] for i in wide}) == 1, "Different destination list")
    shape = {i: tuple(tuple(map(D, limits[i][k])) for k in FEATURES) for i in wide}
    check(all(0 < a <= b for spec in shape.values() for a, b in spec), "Missing physical ranges")

    def key(i):
        return number(forms[i][AMOUNT]), number(forms[i][USAGE])

    buckets = defaultdict(list)
    for i in wide:
        buckets[key(i)].append(i)
    for members in buckets.values():
        # A common feasible point in the five reported intervals. This
        # does not guarantee qualification or joint manufacturability.
        for spans in zip(*(shape[i] for i in members), strict=True):
            check(max(a for a, b in spans) <= min(b for a, b in spans), "No common grade")

    def exact(i):
        return {origin[j] for j in buckets[key(i)] if shape[i] == shape[j]}

    def overlap(i):
        return {origin[j] for j in buckets[key(i)]}

    choices = {
        "filed": [(key(i)[0], {origin[i]}) for i in wide],
        "same_limits": [(key(i)[0], exact(i)) for i in wide],
        "common_point": [(key(i)[0], overlap(i)) for i in wide],
        "unrestricted": [(key(i)[0], groups) for i in wide],
        "one_per_scale": [(q, overlap(members[0])) for (q, _), members in buckets.items()],
    }
    return groups, choices


def allocation(wide, forms, suppliers, limits, series):
    groups, choices = alternatives(wide, forms, suppliers, limits)
    trials = defaultdict(list)
    dates = [t for t in DATES if t >= 202407]
    for j in range(len(dates) - 11):
        year = dates[j : j + 12]
        supply = {g: sum(series[t, c, CONS] for t in year for c in g) for g in groups}
        for label, needs in choices.items():
            trials[label].append(deficit(supply, needs))
        if year[0] == 202501:
            total = sum(supply.values())
            calendar = j
            pooled = at_rate(
                year,
                [sum(series[t, c, CONS] for g in groups for c in g) for t in year],
                sum(q for q, _ in choices["filed"]),
            )
            check(pooled["annual"] == total, "Repeated origin")
            check(choices["filed"], "No applications")
            own = Counter()
            for q, origins in choices["filed"]:
                (g,) = origins
                own[g] += q
            check(
                sum(max(0, v - supply[g]) for g, v in own.items()) == trials["filed"][-1],
                "Independent grouped deficit",
            )
            gaps = {"_".join(sorted(k)): max(0, v - supply[k]) for k, v in own.items()}
    check(len(trials["filed"]) == 17, "Incomplete starts")
    extended = {g: sum(series[t, c, CONS] for t in dates for c in g) for g in groups}
    uk = frozenset({"United Kingdom"})
    check(uk in groups, "Missing United Kingdom")
    largest = max(q for q, r in choices["filed"] if r == {uk})
    check(extended[uk] < largest, "Single UK comparison changed")
    outside = deficit(extended, choices["filed"])
    return {
        "annual_2025_origin_pool": total,
        "if_fully_pooled_uniform_2025": pooled,
        "if_all_28_months": {
            "filed_gap": outside,
            "uk_largest_request": largest,
            "uk_entries": extended[uk],
        },
        "route_rows": sum(len(suppliers[i]) for i in wide),
        "if_sum_route_rows": sum(number(r["ExclusionQty"]) for i in wide for r in suppliers[i]),
        "as_filed_2025_by_source_gap": gaps,
        "scenarios": {
            label: {
                "need": sum(v for v, _ in choices[label]),
                "count": len(choices[label]),
                "gap_2025": g[calendar],
                "range": [min(g), max(g)],
                "years_with_enough": g.count(0),
            }
            for label, g in trials.items()
        },
    }
