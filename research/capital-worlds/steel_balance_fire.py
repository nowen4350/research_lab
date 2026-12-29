"""Turkish mill disruption, mirror trade and a downstream check. Historical only."""

import json
from calendar import month_name
from collections import Counter
from fractions import Fraction as F
from itertools import accumulate
from urllib.parse import urlencode

from steel_balance_appendix import CIF, DUTY, ORIGINS, read
from steel_balance_census import CONS, DATES, GEN, PLATE_CODE, WORLD
from steel_balance_crown import DE, TR, crown, html
from steel_balance_mill import KG_PER_ST
from steel_balance_routes import combine, crosswalk, geography
from steel_balance_sources import HERE, number, pages, require
from trade_forecast_data import check

US = 842
TIN = PLATE_CODE[:6]
CODES = ("721011", TIN, "721210", "721050", "721049")
YEARS = (2024, 2025)
DATES_24 = [t for t in DATES if t // 100 in YEARS]


def disturbance(folder, doc):
    require(doc(169), "Erdemir", "Tosyali Toyo")
    require(
        doc(172),
        "In March 2025, Toysali suspended production",
        "its rolling lines, following a fire",
        "approximately three months",
    )
    require(doc(71), "a fire at a mill in Turkey limited supply for about four months in 2025")
    require(
        html(folder, "fireGMK"),
        "07 March 2025",
        "suspended production at one of the rolling lines at its Osmaniye plant after a fire",
    )
    require(
        pages(folder / "proc10896.pdf")(11),
        "Granted product exclusions shall remain effective",
        "until excluded product volume is imported",
        "March 12, 2025",
    )
    require(pages(folder / "proc10947.pdf")(3), "June 4, 2025", "50 percent ad valorem")
    require(
        pages(folder / "imtstime.pdf")(117),
        "Timing of recording",
        "warehousing while waiting to clear customs formalities",
    )


def selection(t):
    kind = "M" if t > 9999 else "A"
    prior = t == 2023 or 202301 <= t <= 202312
    label = "lag" if prior else "fire"
    params = dict(
        reporterCode=792,
        period=str(t),
        partnerCode="0,842",
        partner2Code=0,
        cmdCode=TIN if prior else ",".join(CODES),
        flowCode="X",
        customsCode="C00",
        motCode=0,
        maxRecords=500,
    )
    url = f"https://comtradeapi.un.org/public/v1/preview/C/{kind}/HS?" + urlencode(params)
    return f"{label}{kind}792_{t}.json", url, kind


def read_part(data, t, kind):
    """Never substitute an auxiliary quantity for missing net weight."""
    check(data["error"] == "" and 0 < data["count"] == len(data["data"]) < 500, "Comtrade page")
    result = {}
    for row in data["data"]:
        key = (t, row["partnerCode"], row["cmdCode"])
        check(
            row["typeCode"] == "C"
            and row["freqCode"] == kind
            and row["period"] == str(t)
            and row["reporterCode"] == 792
            and row["flowCode"] == "X"
            and row["partnerCode"] in (0, US)
            and row["partner2Code"] == row["motCode"] == 0
            and row["cmdCode"] in CODES
            and row["customsCode"] == "C00"
            and row["classificationCode"] == "H6"
            and row["isOriginalClassification"] is True
            and row["isReported"] is False
            and row["isAggregate"] is True
            and row["isNetWgtEstimated"] is False
            and key not in result,
            "Wrong trade series or duplicate",
        )
        w = row["netWgt"]
        check(w is None or w > 0 and int(w) == w, "Invalid net kg")
        result[key] = None if w is None else int(w)
    return result


def kg(mass, t, partner, code=TIN):
    """Absent line contributes zero to reported exports. A blank weight is unobserved."""
    v = mass.get((t, partner, code), 0)
    check(v is not None, "Missing export mass")
    return v


def reconcile(mass):
    tested = 0
    for year in YEARS:
        for p in (0, US):
            for code in CODES:
                cells = [(t, p, code) for t in DATES_24 if t // 100 == year]
                annual = (year, p, code)
                if annual in mass and mass[annual] is None:
                    check(any(k in mass and mass[k] is None for k in cells), "Missing only annual")
                    continue
                total = sum(kg(mass, *key) for key in cells)
                check(total == kg(mass, *annual), "Annual vs monthly exports")
                tested += annual in mass
    return tested


def exporter(folder):
    def ref(name, code):
        d = json.loads((folder / name).read_bytes())["results"]
        (row,) = [x for x in d if x["id"] == code]
        return row

    partner = ref("firepartners.json", US)
    check(
        partner["PartnerCodeIsoAlpha3"] == "USA"
        and partner["partnerNote"] == "USA, Puerto Rico and US Virgin Islands"
        and ref("firereporters.json", 792)["reporterCodeIsoAlpha3"] == "TUR",
        "Partner scope",
    )
    ledger = json.loads((HERE / "steel_balance_inputs.json").read_bytes())["documents"]
    mass = {}
    blank = estimated = 0
    for t in [*YEARS, *DATES_24]:
        name, url, kind = selection(t)
        check(ledger[name][0] == url, "Unrecognized export selection")
        d = json.loads((folder / name).read_bytes())
        mass.update(read_part(d, t, kind))
        for row in d["data"]:
            if kind == "M" and row["cmdCode"] == TIN:
                blank += row["qty"] == 0 and row["netWgt"] > 0
                estimated += row["isQtyEstimated"]
    missing = {k for k, v in mass.items() if v is None}
    check(missing == {(t, 0, "721049") for t in (2024, 202407, 202408)}, "Missing weights")
    check(
        all(
            kg(mass, t, US, c) <= kg(mass, t, 0, c)
            for t in [*YEARS, *DATES_24]
            for c in CODES
            if (t, 0, c) not in missing
        ),
        "Partner exceeds world",
    )
    return mass, {
        "records": len(mass),
        "numeric_annual_matches": reconcile(mass),
        "unusable": len(missing),
        "monthly_721012_qty_zero_positive_mass": blank,
        "monthly_721012_qty_estimated": estimated,
    }


def unmatched(exports, receipts, start, low, high):
    """Minimum unmatched receipts. Each dispatch is used once at delay in [low,high].

    Match the oldest eligible dispatch first. Exchanging a later one with an
    older one today keeps it eligible wherever the older one was used later.
    Capacity before the first scored receipt is freely available within the lag.
    """
    check(
        len(exports) == len(receipts) > start >= high >= low >= 0
        and min(exports) >= 0
        and min(receipts) >= 0,
        "Incomplete lag support",
    )
    left = list(exports)
    gap = 0
    for i in range(start, len(receipts)):
        remainder = receipts[i]
        for j in range(i - high, i - low + 1):
            use = min(left[j], remainder)
            left[j] -= use
            remainder -= use
        gap += remainder
    return gap


def unmatched_both(exports, receipts, low, high):
    """Minimum total kg left over on either side with free calendar edges.

    Interior receipts must be supplied by observed exports. Match as many
    as possible. A maximum interior matching extends to maximum total flow
    without losing any covered receipt by augmenting paths (split integer kg).
    Other receipts can use dispatches before or after the observed period.
    Reverse time and exchange sides to measure uncovered exports.
    """
    n = len(exports)
    check(0 <= low <= high < n and len(receipts) >= n + high, "Incomplete reverse window")
    y = receipts[: n + high]
    x = [*exports, *([0] * high)]
    lost_y = unmatched(x[: n + low], y[: n + low], high, low, high)
    lost_x = unmatched(y[::-1], x[::-1], high, low, high)
    return lost_x, lost_y


def transit(exports, receipts, low, high):
    """Opening kg in transit needed to match every kg on both sides.

    Records begin together, receipts extend through the latest arrival of
    the last known dispatch. Earlier dispatch dates and subsequent volumes
    are free. For cumulative receipts through t months, all dispatches
    through t-high must have arrived. Dispatches after t-low are too late.
    The two sets of inequalities suffice by matching in calendar order.
    """
    n = len(exports)
    check(
        n > 0
        and 0 <= low <= high
        and len(receipts) >= n + high
        and min(exports) >= 0
        and min(receipts) >= 0,
        "Incomplete two-sided window",
    )
    x = list(accumulate(exports, initial=0))
    y = list(accumulate(receipts, initial=0))
    minimum = max(y[i] - x[max(i - low, 0)] for i in range(n + low + 1))
    maximum = min(y[i] - x[i - high] for i in range(high, n + high + 1))
    return minimum, maximum


def transit_check(mass, sums, field, first):
    dates = [t for t in DATES if t // 100 >= first]
    exports = [kg(mass, t, US) for t in dates if t <= 202512]
    imports = [sums[t, TR, field] for t in dates]
    result = {}
    for low in (0, 1, 2):
        checks = {h: transit(exports, imports, low, h) for h in range(low, 11)}
        ok = [h for h, (a, b) in checks.items() if a <= b]
        gaps = {h: unmatched_both(exports, imports, low, h) for h in checks}
        check(
            {h for h, g in gaps.items() if g == (0, 0)} == set(ok),
            "Independent mirror feasibility check",
        )
        result[str(low)] = {
            "minimum_feasible_max_delay": min(ok, default=None),
            "opening_range_at_minimum": list(checks[min(ok)]) if ok else None,
            "unmatched_exports_then_us_by_max_delay": {
                str(h): list(v) for h, v in gaps.items() if h in (2, 3, 4, 5, 7, 10)
            },
        }
    return result


def quarter_bound(mass, sums, field):
    """Sharp earlier share at 1-4 months with 2024-25 dispatches.

    Only May can contribute to June. Fix all of May to June or July,
    subtract the chosen flow on both sides, then test the remainder.
    """
    x = [kg(mass, t, US) for t in DATES_24]
    y = [sums[t, TR, field] for t in DATES if t >= 202401]
    check(DATES_24[16] == 202505 and x[15] == 0 and x[16] > 0, "Changed quarter support")
    for dest in (17, 18):
        a, b = x.copy(), y.copy()
        b[dest] -= a[16]
        a[16] = 0
        lo, hi = transit(a, b, 1, 4)
        check(lo <= hi, "Quarter extreme infeasible")
    total = sum(y[15:18])
    return [total - x[16], total]


def earlier(folder, mass):
    ledger = json.loads((HERE / "steel_balance_inputs.json").read_bytes())["documents"]
    data = {}
    for t in [2023, *range(202301, 202313)]:
        name, url, kind = selection(t)
        check(ledger[name][0] == url, "Earlier selection")
        rows = read_part(json.loads((folder / name).read_bytes()), t, kind)
        check(
            all(k[2] == TIN and v is not None for k, v in rows.items())
            and kg(rows, t, 0) >= kg(rows, t, US),
            "Earlier lines",
        )
        data.update(rows)
    check(data.keys().isdisjoint(mass.keys()), "Previous dates overlap")
    gaps = {
        str(p): kg(data, 2023, p) - sum(kg(data, t, p) for t in range(202301, 202313))
        for p in (0, US)
    }
    check(gaps == {"0": 39, "842": 2}, "Check prior annual revision")
    return data, {"records": len(data), "annual_minus_months": gaps}


def alignment(mass, sums):
    x = [kg(mass, t, US) for t in DATES_24]
    out = {}
    for label, field in [("general", GEN), ("consumption", CONS)]:
        y = [sums[t, TR, field] for t in DATES_24]
        # Exact coincident totals over positive export months including late 2025.
        exact = [
            sum(
                v > 0 and sums[DATES[DATES.index(t) + k], TR, field] == v
                for t, v in zip(DATES_24, x, strict=True)
            )
            for k in range(6)
        ]
        out[label] = {
            "positive_exact_by_lag_0_to_5": exact,
            "if_all_matched_lag_one_to_four_2024_start_q2_prior_range": quarter_bound(
                mass, sums, field
            ),
            "two_sided_by_first_year_and_low_delay": {
                str(first): transit_check(mass, sums, field, first) for first in (2023, 2024)
            },
            "matched_window_signed_US_minus_TR": sum(y[14:19]) - sum(x[12:17]),
            "receipts_july_2024_december_2025": sum(y[6:]),
            "min_unmatched_lag_zero_to_k": [unmatched(x, y, 6, 0, k) for k in range(7)],
            "min_unmatched_lag_one_to_k": [unmatched(x, y, 6, 1, k) for k in range(1, 7)],
            "min_unmatched_fixed_lag": [unmatched(x, y, 6, k, k) for k in range(7)],
        }
    return out


def quarter_totals(mass):
    """Calendar comparisons. For zinc-coated controls use Q1 and Q2 only."""
    return {
        code: {
            label: [
                [
                    sum(kg(mass, 100 * y + m, p, code) for m in range(i, i + 3))
                    for i in ((1, 4) if code == "721049" else (1, 4, 7, 10))
                ]
                for y in YEARS
            ]
            for label, p in (("US", US), ("world", 0))
        }
        for code in CODES
    }


def broad_rows(a, b, c, w):
    check(min(a, b, c) >= 0 and a + b + c <= w, "Overlapping origins")
    return a, b, c, a + b + c, w - a - b - c, w


def control(folder, doc):
    weight, money, _ = read(folder)
    flow = Counter()
    for (t, _, origin, m), v in (weight | money).items():
        flow[t, origin, m] += v

    def vector(t, field):
        return broad_rows(*(flow[t, c, field] for c in (*ORIGINS, WORLD)))

    text = doc(114)
    require(
        text,
        "Table 4.10",
        "Quantity in short tons",
        "Year Month China Taiwan Turkey Subject sources Nonsubject sources All import sources",
    )
    seen = set()
    counts = Counter()
    for line in text.splitlines():
        if not line.startswith("20"):
            continue
        year, month, *observed = line.split()
        t = 100 * int(year) + list(month_name).index(month)
        check(t not in seen, "Repeated month")
        seen.add(t)
        for j, (cell, q, c, d) in enumerate(
            zip(observed, vector(t, CONS), vector(t, CIF), vector(t, DUTY), strict=True)
        ):
            if cell == "—":
                counts["dash"] += 1
                continue
            counts["numbers"] += 1
            correct = abs(number(cell) - q / KG_PER_ST) <= F(1, 2)
            counts["short_tons"] += correct
            counts["cif_duty_thousands"] += abs(number(cell) - F(c + d, 1000)) <= F(1, 2)
            if j == 2:
                counts["turkey_numbers"] += 1
                counts["turkey_short_tons"] += correct
    check(seen == {t for t in DATES if 202301 <= t <= 202512}, "Monthly imports")
    return dict(counts), flow


def quarters(flow, origins):
    out = {}
    for c in origins:
        out[c] = {}
        for name, field in [("general", GEN), ("consumption", CONS)]:

            def total(y, i, field=field, c=c):
                return sum(flow[100 * y + m, c, field] for m in range(i, i + 3))

            out[c][name] = {
                "q2": [total(y, 4) for y in YEARS],
                "differences_starts_april_to_september": [
                    total(2025, i) - total(2024, i) for i in range(4, 10)
                ],
                "annual": [sum(total(y, i) for i in (1, 4, 7, 10)) for y in YEARS],
            }
    return out


def fire(folder, doc, observed):
    disturbance(folder, doc)
    mass, flags = exporter(folder)
    prior, counts = earlier(folder, mass)
    flags["prior_2023"] = counts
    districts, _ = crosswalk(folder)
    _, cells = geography(folder, "all_district", "2023", districts, False)
    sums = combine(cells, districts)
    exports = quarter_totals(mass)
    thin = quarters(sums, (*ORIGINS, DE, WORLD))
    q2 = thin[TR]["general"]["q2"][1]
    other = max(0, q2 - exports[TIN]["US"][1][1])
    units, flow = control(folder, doc)
    return {
        "export_audit": flags,
        "exports_2024_then_2025": exports,
        "us_721012": thin,
        "q2_2025_general_outside_same_quarter": other,
        "alignment": alignment(mass | prior, sums),
        "table_4_10": units,
        "us_wide": quarters(flow, (*ORIGINS, WORLD)),
        "crown": crown(folder, doc, observed),
    }
