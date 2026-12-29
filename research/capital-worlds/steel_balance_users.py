"""Separate a packer's reported material use from national supply and customer service."""

import json
import math
import re
from datetime import date
from fractions import Fraction
from hashlib import sha256

from pypdf import PdfReader
from steel_balance_sources import compact, number, pages, readings, require
from trade_forecast_data import check


def seneca_table(file, record, year):
    """The figures on the PDF page are images. Bind the human reading to each image.

    Both the picture and its alpha mask matter. On these pages the *digits*
    are in the alpha masks. Cross-total six printed weights to independent text.
    """
    page = PdfReader(file).pages[record["page"] - 1]
    text = compact(page.extract_text())
    require(text, "Primary Packaging", "ends by 10%", "300 size cans in 2016")
    totals = re.findall(rf"primary packaging used in fiscal {year} was ([\d,]+) pounds", text)
    check(len(totals) == 1, "Wrong fiscal year or units")
    total = number(totals[0])
    pictures = page["/Resources"]["/XObject"]
    check(set(record["digests"]) == {"/Im0", "/Im1"}, "Need table and chart")
    for name, expected in record["digests"].items():
        obj = pictures[name]
        check(obj["/Subtype"] == "/Image", "Expected embedded graphic")
        digests = [sha256(x.get_data()).hexdigest() for x in (obj, obj["/SMask"])]
        check(expected == digests, "Unexpected source graphic")
    weights = record["lb"]
    check(
        len(weights) == 6
        and all(type(w) is int and w > 0 for w in weights)
        and sum(weights) == total,
        "Packaging weights do not foot",
    )
    share = record["steel_pie_tenths_pct"]
    return {
        "steel_lb": weights[0],
        "primary_lb": total,
        "table_share_pct": round(100 * weights[0] / total, 3),
        "pie_pct": share / 10,
        "agree": round(1000 * weights[0] / total) == share,
    }


def packer(folder):
    require(pages(folder / "sen23wb.pdf")(19), "300 size cans in 2016")
    transcription = json.loads((folder / "seneca_transcription.json").read_bytes())
    check(
        transcription["fields"]
        == ["steel", "glass", "PET/plastic", "polyethylene", "mixed_plastic", "pouches"],
        "Packer table order",
    )
    reports = transcription["reports"]
    expected = {"2024": ("sen24wb.pdf", 25), "2025": ("sen25wb.pdf", 26), "2026": ("sen26.pdf", 26)}
    check({k: (r["file"], r["page"]) for k, r in reports.items()} == expected, "Report coverage")
    rows = {}
    for year, (file, _) in expected.items():
        row = seneca_table(folder / file, reports[year], year)
        if rows:
            old = rows[str(int(year) - 1)]
            row["steel_change_lb"] = row["steel_lb"] - old["steel_lb"]
            row["other_change_lb"] = row["primary_lb"] - old["primary_lb"] - row["steel_change_lb"]
            row["steel_change_pct"] = round(100 * row["steel_change_lb"] / old["steel_lb"], 3)
        rows[year] = row
    check(
        reports["2024"]["digests"]["/Im1"] == reports["2025"]["digests"]["/Im1"],
        "Recheck repeated pie",
    )
    check([row["agree"] for row in rows.values()] == [True, False, True], "New pie disagreement")
    require((folder / "senplant.html").read_text(), "Baraboo", "Payette", "billions of cans")
    year25 = pages(folder / "senAnnual25.pdf")
    year26 = pages(folder / "senAnnual.pdf")
    for report, y in ((year25, 2025), (year26, 2026)):
        require(report(55), f"fiscal year ended March 31, {y}")
        require(report(9), "increased steel coil purchases")
    require(year25(4), "70-75%", "below capacity", "fifty-two week")
    require(year25(9), "higher inventory levels for finished goods")
    require(year26(4), "over 90%", "use of the containers")
    require(year26(5), "Co-pack", "over 17%", "full requirements", "weather-related shortfalls")
    require(year26(11), "can manufacturing line in September 2024")
    return rows


def filing_dates(first):
    """Private link keys and filing dates in the first decision."""
    dates = {}
    for line in first.splitlines():
        if not re.match(r"^\d{6} ", line):
            continue
        key, m, d, y, *_ = line.split()
        check(key not in dates, "Duplicate petition")
        month = {"Oct.": 10, "Jan.": 1, "Mar.": 3}[m]
        dates[key] = date(int(y), month, int(d.rstrip(",")))
    return dates


def order_windows(first, later):
    """Check filing windows in the two public decisions. These are not transit times."""
    dates = filing_dates(first)
    rows = re.findall(
        r"((?:\d{6}; )*\d{6}) (April|October|January|March) (\d+), (\d{4}) \((\d+) days\)",
        compact(later),
    )
    months = {"April": 4, "October": 10, "January": 1, "March": 3}
    durations, elapsed = [], []
    for group, month, day, year, length in rows:
        end = date(int(year), months[month], int(day))
        for key in group.split("; "):
            start = dates.pop(key, None)
            check(start is not None and end > start, "Inconsistent deadline")
            elapsed.append((end - start).days)
            durations.append(int(length))
    check(not dates and len(durations) == 8, "Incomplete filing table")
    return {
        "label": {str(d): durations.count(d) for d in sorted(set(durations))},
        "date_difference": {str(d): elapsed.count(d) for d in sorted(set(elapsed))},
    }


def buyer_case(folder):
    """A buyer, a mill and an adjudicated disagreement about possible supply.

    Never link the distinct grade request to one of the foreign orders.
    """
    before = pages(folder / "sen23cit.pdf")
    after = pages(folder / "sen24cit.pdf")
    appeal = pages(folder / "senfc.pdf")
    require(before(6), "in 2014", "limited volume that was below its needs")
    require(
        before(8),
        "November 20, 2020, April 22, 2021, and May 3, 2021",
        "could supply 100 percent",
    )
    # The initial decision's November year differs from the later opinion.
    require(before(9), "November 29–30, 2023", "throughout 2020 and much of 2021", "spot sales")
    require(before(25), "remanded for reconsideration", "275504, are remanded")
    require(after(7), "Before 2014", "from Japan and China", "from China and Turkey")
    window = order_windows(before(7), after(9) + " " + after(10))
    require(after(13), "November 29, 2021", "from February 2022 to April 2022", "small fraction")
    require(after(15), "spot shipments", "for deliveries in 2018")
    require(after(16), "four months after")
    require(
        after(17), "does not pertain to the particular orders", "fulfilled by foreign suppliers"
    )
    require(after(18), "all eight exclusion requests")
    require(after(24), "120 (for TFS)", "270 (for ETP)", "170 (for TFS)", "360 (for ETP)")
    require(appeal(1), "nonprecedential")
    require(appeal(2), "Japan and China", "from China and Turkey")
    require(appeal(3), "six months after", "again denied each request")
    require(appeal(4), "dates of the exclusion requests")
    require(appeal(6), "AFFIRMED", "05/15/2026")
    asked = re.findall(r"116RS,\D{1,25}([\d,]+) tons", compact(after(17)))
    check(len(asked) == 1 and f"({asked[0]} tons)" in after(13), "Separate spot inquiry")

    annual = {i: pages(folder / f"senAnnual{i}.pdf") for i in range(21, 25)}
    require(annual[21](4), "weather stress", "labor shortages", "2020 planting")
    require(
        annual[22](4),
        "bunching",
        "deliver the tonnage required",
        "ran out of sweet corn",
        "for several months",
        "pandemic related demand",
    )
    require(annual[22](5), "availability, cost and lead times", "steel")
    filing = pages(folder / "sen10k22.pdf")
    require(filing(2), "fiscal year ended March 31, 2022")
    require(filing(12), "two plants that manufacture empty cans", "all the can sizes needed")
    require(annual[23](4), "sweet corn, coming in well over budget", "planned inventory of steel")
    require(annual[24](4), "92% of the budgeted crop", "over 90%", "trim back steel inventory")
    return {
        "requests_by_commerce_window_days": window,
        "116RS_separate_quantity_tons_unspecified": number(asked[0]),
    }


def producer(folder, us):
    """Never sum a firm's customer sectors into industry deliveries."""
    f = pages(folder / "steel24.pdf")
    block = f(127).split("Steel Shipments by Market - USSE")[0]
    require(block, "North American Facilities", "Thousands of net tons", "2024 2023 2022 2021 2020")
    require(f(93), "December 2023", "USS-UPI", "indefinitely idled")
    result = {}
    for group, label in [
        ("packaging", "Containers and packaging"),
        ("transport", "Transportation and automotive (b)"),
        ("all", "Total"),
    ]:
        later = readings(block, label, 5)[::-1]
        check(us[group][1:] == later[:-1], "US Steel overlapping vintages disagree")
        result[group] = us[group] + later[-1:]
    # An adverse control. The older North America boundary changes mid-2014.
    older = pages(folder / "steel17.pdf")(154)
    require(older, "2017 2016 2015 2014 2013", "USSC after September 15, 2014")
    legacy = readings(older.split("Steel Shipments by Market - USSE")[0], "Containers", 5)
    result["incomparable_2014_15_change"] = legacy[2] - legacy[3]
    return result


def intersection(n, *counts):
    """Sharp marginal-only range. Cover as many people as possible with complements."""
    check(
        type(n) is int and n > 0 and counts and all(type(t) is int and 0 <= t <= n for t in counts),
        "Incompatible survey counts",
    )
    return [max(0, n - sum(n - t for t in counts)), min(counts)]


def overlap_average(n, common, mean, radius):
    """Limits on the common subgroup's mean. Each rating is between 0 and 100."""
    check(
        1 <= common <= n and 0 <= mean <= 100 and radius >= 0,
        "Invalid rating or overlap",
    )
    # Put the unpaired ratings at 100 (lower bound) or zero (upper bound)
    # with truncation to the feasible support of the paired observations.
    return (
        max(0, Fraction(n * (mean - radius) - 100 * (n - common), common)),
        min(100, Fraction(n * (mean + radius), common)),
    )


def delivery_contrast():
    """Sensitivity to unknown composition of the two 2023 purchaser groups.

    Assume equal weights within each source and rounding to nearest 0.1 pp.
    Using counts alone permits 6 to 9 common raters. A contrast is foreign
    minus domestic among the SAME raters. No pairing between suppliers is needed.
    """
    lo, hi = intersection(14, 9, 11)
    ranges = {}
    for k in range(lo, hi + 1):
        a, b = overlap_average(9, k, Fraction("64.4"), Fraction("0.05"))
        c, d = overlap_average(11, k, Fraction("73.9"), Fraction("0.05"))
        ranges[str(k)] = [math.floor(100 * (c - b)) / 100, math.ceil(100 * (d - a)) / 100]
    return ranges


def buyer_ranges():
    """One common respondent universe per calculation. Never match across inquiries."""
    return {
        "review_2018_n11_all_bought_domestic_and_imported": {
            "end_user_difficulty_getting_enough": intersection(11, 9, 5),
            "end_user_difficulty_and_us_demand_down": intersection(11, 9, 5, 9),
            "difficulty_and_own_product_demand_down": intersection(11, 5, 6),
            "food_can_maker_difficulty": intersection(11, 6, 5),
        },
        "final_2024_n26": {
            "domestic_and_china": intersection(26, 21, 12),
            "can_maker_and_china": intersection(26, 15, 12),
            "can_maker_and_domestic_and_china": intersection(26, 15, 21, 12),
            # Same 26 respondents before and after the January 2023 filing.
            # Count explicit reports only. Missing answers are never promoted.
            "china_and_pre_constraints": intersection(26, 12, 18),
            "china_and_post_no_constraints": intersection(26, 12, 23),
            "china_and_pre_constraints_and_post_none": intersection(26, 12, 18, 23),
            "domestic_and_china_and_post_none": intersection(26, 21, 12, 23),
            "pre_constraints_and_post_none": intersection(26, 18, 23),
            "can_maker_and_pre_constraints_and_post_none": intersection(26, 15, 18, 23),
            "pre_constraints_and_post_none_and_market_down_2022_23": intersection(
                26, 18, 23, 8 + 7
            ),
            "pre_constraints_and_post_none_and_end_demand_down_overall": intersection(
                26, 18, 23, 11 + 2
            ),
            "sought_less_2023_and_post_none": intersection(26, 8, 23),
        },
        "review_2024_n22": {
            "can_maker_constraints_no_declined_acceptance": intersection(22, 12, 17, 18),
            "domestic_and_non_japan_imports_and_constraints": intersection(22, 17, 18, 17),
            "same_and_no_declined_acceptance": intersection(22, 17, 18, 17, 18),
            "common_otif_raters_out_of_14": intersection(14, 9, 11),
        },
    }


def service_evidence(folder):
    """Guard who is reporting, the time at risk and which questions were answered."""
    before = pages(folder / "pub4795.pdf")
    require(before(75), "Ten of the 11", "All 11", "shut down production lines", "Five purchasers")
    require(
        before(71),
        "11 questionnaire responses",
        "Nine responding purchasers are end users",
        "Six firms indicated that they produce food cans",
        "All of the 11 responding purchasers purchased domestic TCCSS and imports",
    )
    require(before(75), "difficulty acquiring needed levels", "2016 and 2017")
    require(
        before(78),
        "June to October",
        "Increase No change Decrease Fluctuate",
        "Purchasers --- 1 9 1",
        "Purchasers 2 2 6 1",
    )
    final = pages(folder / "pub5492.pdf")
    require(final(46), "20 responding", "thirteen", "subset")
    require(final(63), "turned down", "6,000 short tons")
    require(final(64), "8.5 percent", "10 percent tolerances")
    require(final(107), "26 usable", "Fifteen", "8.5 million short tons", "more than once")
    require(final(107), "21 purchased domestic", "12 from China", "Fifteen purchasers are can")
    require(
        final(126),
        "supply constraints since January 2020",
        "18 of 26 purchasers reported that they had experienced",
        "before the filing of the petition on January 18, 2023",
    )
    require(final(127), "delays, refusals, and allocation limits", "primarily in 2020 and 2021")
    require(
        final(129),
        "post-petition period",
        "23 of 26 purchasers indicated that there have been no supply constraints",
    )
    require(
        final(146),
        "Table II-15",
        "Fluctuate down Steadily decrease",
        "Domestic demand: 2022-23 Purchasers 0 4 3 8 7",
        "products: All years Purchasers 1 2 3 11 2",
    )
    require(final(135), "little to no effect", "Five purchasers", "ten indicated")
    require(
        final(161),
        "Table II-25",
        "Superior Comparable Inferior",
        "Availability – product >45 inches U.S. vs China 0 2 6",
        "Delivery time U.S. vs China 7 4 1",
        "Reliability of supply U.S. vs China 4 7 2",
    )
    require(final(152), "all of the specifications for four purchasers")
    require(final(153), "did not supply totals")
    require(final(154), "10 of 20", "United States 6 10 6 0 4")
    require(final(130), "differs by contract")
    for page in range(414, 422):
        text = final(page)
        require(text, f"Table F-{1 + (page - 414) // 2}", "three largest contracts")
        rows = [line.split() for line in text.splitlines() if line.startswith("*** ")]
        check(rows and all(set(row) == {"***"} for row in rows), "Review contract quantities")
    require(final(256), "sought any additional volumes", "table V-4")
    require(final(413), "Eighteen purchasers", "0-25 percent")
    later = pages(folder / "pub5507.pdf")
    require(later(21), "substantively identical", "5492")
    require(
        later(111),
        "22 usable questionnaire",
        "Twelve purchasers are can producers",
        "17 purchased the domestic product",
        "18 purchased imports of TCCSS from other sources",
    )
    require(later(127), "Seventeen of 22", "supply constraints")
    require(later(130), "Fourteen of the 22", "nine purchasers", "11 purchasers")
    require(later(231), "less than 41 inches", "unsolicited revision", "initial submission")
    require(later(232), "2023 Q2 *** *** *** *** ***")
    require(later(128), "18 of 22", "declined acceptance")
    require(
        later(130),
        "9 purchasers",
        "6 reported",
        "64.4 percent",
        "73.9 percent",
        "six purchasers",
        "50 percent or below",
    )
    member = pages(folder / "cmidata.pdf")
    require(member(4), "100%", "86%", "64%", "58%", "22%")
    brief = pages(folder / "cmi.pdf")
    require(brief(73), "Can Corp", "800 million three-piece")
    require(brief(110), "Ernest Haynes", "Sonoco")
    require(brief(116), "June of 2021", "spot market")
    require(
        brief(117),
        "G3",
        "production line",
        "not enough material",
        "three qualified",
        "two other foreign",
        "September",
    )
    require(brief(121), "over-inventoried", "decreases in demand")
    require(brief(122), "/s/ Ernest Haynes")
    require(brief(123), "REDACTED")
    early = pages(folder / "earn15.pdf")
    require(early(2), "metal container business", "approximately 5 percent", "smaller size cans")
    require(
        final(151),
        "over 99 percent",
        "slightly more than four months",
        "Eighteen of 26",
        "1 month to 18 months",
        "Jintai",
        "trial in 2021",
        "re-trial in 2022",
    )
    require(final(53), "limited or emergency basis", "Petitioners", "width restriction")
    require(final(64), "failed to comply with the contractual requirement")
    require(later(128), "refused delivery", "more than 6 months")
    require(later(129), "175,000 tons", "lost West Coast", "UPI’s closure")
    require(later(130), "15 responding purchasers", "All six", "Midwest plant")
    require(brief(118), "December 2021", "deliveries going back to June")
    witness = pages(folder / "siltest.pdf")
    require(witness(1), "Michael Arena", "February 27, 2018", "Silgan Containers")
    require(witness(2), "850,000 - 900,000 tons of tin mill steel")
    require(witness(10), "convenience ends", "lower gauge", "more inventory")
    later_filing = pages(folder / "postwb.pdf")
    require(later_filing(1), "CMI Importers Coalition", "January 12, 2024", "Total Pages: 364")
    require(
        later_filing(30),
        "Sonoco did briefly run 38-inch",
        "shortage in 2021-2022",
        "wear on tooling",
        "Trivium",
        "Crown",
    )
    require(later_filing(31), "7,500 tons against the 75,000-ton commitment")
    require(
        later_filing(34),
        "44.5-inch",
        "maximum of 42 inches",
        "7,500 tons",
        "70,000-ton commitment",
        "purchase orders",
    )
    require(later_filing(35), "qualification", "tolerances", "Silgan did not simply refuse")
    require(
        pages(folder / "earn24.pdf")(5),
        "smaller containers for pet food",
        "larger containers",
        "planned reduction",
        "prematurely ended",
    )
    # The association's second brief uses two different targets for a single buyer.
    return 70000
