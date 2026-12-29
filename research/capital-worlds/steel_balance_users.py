"""Separate a packer's reported material use from national supply and customer service."""

import json
import re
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


def service_evidence(folder):
    """Guard who is reporting, the time at risk and which questions were answered."""
    before = pages(folder / "pub4795.pdf")
    require(before(75), "Ten of the 11", "All 11", "shut down production lines", "Five purchasers")
    require(before(78), "Purchasers --- 1 9 1")
    final = pages(folder / "pub5492.pdf")
    require(final(46), "20 responding", "thirteen", "subset")
    require(final(63), "turned down", "6,000 short tons")
    require(final(64), "8.5 percent", "10 percent tolerances")
    require(final(107), "26 usable", "Fifteen", "8.5 million short tons", "more than once")
    require(final(413), "Eighteen purchasers", "0-25 percent")
    later = pages(folder / "pub5507.pdf")
    require(later(21), "substantively identical", "5492")
    require(later(127), "Seventeen of 22")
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
    # Data above are firm counts, statements and percentages, never tonnage multipliers.
