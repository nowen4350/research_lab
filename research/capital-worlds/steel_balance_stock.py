"""US food-processor inventory check, in reported raw-product equivalent tons.

Never infer a can count or a steel tonnage from this series. The paste split
shows how the inference can fail even with physical pack and stock estimates.
"""

import math
import re
from dataclasses import dataclass
from fractions import Fraction

from steel_balance_sources import compact, number, pages, require
from trade_forecast_data import check

ISSUES = {
    202206: "June 21, 2022",
    202303: "March 30, 2023",
    202306: "June 19, 2023",
    202403: "March 26, 2024",
    202406: "July 2, 2024",
    202412: "January 7, 2025",
    202506: "June 19, 2025",
    202606: "June 24, 2026",
}
Q = r"(\d{1,2},\d{3},000)"


@dataclass(frozen=True)
class Flow:
    opening: int
    pack: int
    supply: int
    end: int
    disappearance: int

    def __post_init__(self):
        check(self.opening + self.pack == self.supply, "Supply identity")
        check(abs(self.supply - self.end - self.disappearance) <= 1000, "Inventory identity")
        check(min(self.opening, self.pack, self.end, self.disappearance) > 0, "Empty flow")

    def changes(self, prior):
        build = self.end - self.opening - prior.end + prior.opening
        pack = self.pack - prior.pack
        d = self.disappearance - prior.disappearance
        return {"pack": pack, "build": build, "disappearance": d, "difference": d - pack + build}


def totals(page, stamp):
    """Use the two industry estimates. Extract only ending stock from the reporter column."""
    year, month = divmod(stamp, 100)
    year += month == 12
    label, n = {3: ("March", 9), 6: ("June", 12), 12: ("December", 6)}[month]
    text = compact(page(2)).lower()
    require(
        text,
        ISSUES[stamp].lower(),
        "u.s. processed tomato supply & movement",
        f"{label.lower()} {year - 2}-{year - 1} {year - 1}-{year}",
        'all positions are stated on a "raw product tons" equivalent basis',
        "nearest 1,000 lbs.",
        "assuming 100% reporting",
        "begins june 1 and ends may 31",
    )
    require(page(1).lower(), f"{label.lower()} 1, {stamp // 100}", "million tons")
    pct = re.findall(r"based on ([0-9.]+)% of the industry reporting data", text)
    check(len(pct) == 1, "Missing reporting share")
    share = Fraction(pct[0]) / 100
    check(0 < share <= 1, "Reporting share")

    def row(key):
        matches = re.findall(
            key + " " + Q + " " + Q + r" -?\d+\.\d% (na|\d{1,2},\d{3},000)\b", text
        )
        check(len(matches) == 1, f"Missing or ambiguous {key}")
        a, b, c = matches[0]
        return number(a), number(b), None if c == "na" else number(c)

    lines = [
        row(r"prior reporting year\)?"),
        row("pack"),
        row("total supply"),
        row(f"{label.lower()} 1 inventory"),
        row(f"{n} month disappearance"),
    ]
    prior, now, reported = zip(*lines, strict=True)
    a, b = Flow(*prior), Flow(*now)
    raw = reported[3]
    check(raw is not None and 0 < raw <= b.end, "Reporter inventory")
    if month == 6:
        check(a.end == b.opening, "Inventory date mismatch")
    if stamp == 202306:
        require(page(1), "just under 3.1 million tons")
        check(b.end > 3100000, "Revisit cover discrepancy")
    if stamp == 202412:
        require(text, "three-year average", "2017- 2019")
    return a, b, (raw, share)


def paste(page, year):
    """Extract two nested scopes in page 3. Keep internal remanufacture separate."""
    text = compact(page(3))
    require(
        text,
        f"{year - 1}-{year}",
        f"June 1, {year}",
        "estimated 99%",
        "including bulk",
        "own remanufacture operations",
        "assuming 100% reporting",
        "in drums, bins, and bulk",
        "do not include",
        "or paste in food service or retail/consumer package sizes",
    )
    values = []
    for name in ("Total Bulk Tomato Paste", "Total Bulk Tomato “Paste for Sale”"):
        for suffix in (
            " Pack",
            " Inventory as of December 1",
            " Inventory as of March 1",
            " Inventory as of June 1",
        ):
            key = re.escape(name + suffix)
            if name.endswith("Paste") and suffix == " Pack":
                key += r" \(including [^)]+\)"
            match = re.findall(key + " " + Q + " " + Q + " " + Q + r"\b", text)
            check(len(match) == 1, "Missing paste pack or stock")
            a, b, r = map(number, match[0])
            check(0 < r <= b and abs(r - Fraction(b * 99, 100)) <= 1000, "Paste reporter column")
            values.append((a, b))
    prev, cur = zip(*values, strict=True)
    for col in (prev, cur):
        check(all(x >= y for x, y in zip(col[:4], col[4:], strict=True)), "Paste scope")
    return prev, cur


def paste_flows(col1, col2):
    def move(i):
        pack, dec, mar, jun = col2[i : i + 4]
        supply = col1[i + 3] + pack
        return (supply - jun, supply - dec, dec - mar, mar - jun)

    return move(0), move(4)


def response(delta_pack, stocks):
    """Three distinct June 1 dates. Compare common and date-specific stock ratios."""
    check(len(stocks) == 3, "Expected three dates")
    fixed = delta_pack
    terms = []
    for (raw, share), factor in zip(stocks, (-1, 2, -1), strict=True):
        check(0 < share <= 1 and raw > 0, "Bad coverage")
        fixed += factor * raw
        terms.append(factor * raw * (1 - share) / share)
    slope = sum(terms)
    crossing = -Fraction(fixed, slope) if slope else None
    return {
        "same_k_0_1_2": [round(fixed + k * slope) for k in range(3)],
        "crossing_k": None if crossing is None or crossing < 0 else round(float(crossing), 4),
        "independent_0_1": [
            math.floor(fixed + sum(min(0, t) for t in terms)),
            math.ceil(fixed + sum(max(0, t) for t in terms)),
        ],
    }


def mix_threshold(small, large, pct):
    """Conditional capacity illustration. Share by raw input, not by number of cans."""
    check(small > large > 0 and 0 <= pct <= 100, "Invalid pack illustration")
    return Fraction(small * pct - large * 100, (small - large) * 100)


def woodland(directory):
    spring = pages(directory / "tsp2016.pdf")
    require(
        spring(1),
        "SPRING 2016",
        "two can suppliers (Silgan Container Company and Ball Container Company)",
        "Foodservice carryover product",
    )
    caps = re.findall(
        r"first peeler is capable of (\d+) tons per hour "
        r"\(([\d,]+) 15oz cans or ([\d,]+) #10 cans per hour\)",
        compact(spring(2)),
    )
    check(len(caps) == 1, "Peeler rates")
    tons, small, large = map(number, caps[0])
    require(
        pages(directory / "tsppouch.pdf")(1),
        "Perfect Tomato Pouches",
        "Organic Tomato Paste",
        "Diced Tomatoes",
    )
    observed = []
    for label, date, issue in (
        ("3", "August 9", 12),
        ("2", "August 23", 13),
        ("", "September 20", 14),
    ):
        crop = compact(pages(directory / f"tspcp{label}.pdf")(1))
        require(
            crop,
            f"{date}, 2021 | Issue No. {issue}",
            "Woodland canning facility",
            "affected our peeling percentage and total cases",
            "San Marzano Style",
            "yield per tons delivered was exceptional",
            "will be limited on availability",
        )
        organic = re.findall(r"organic tomato crop picked out at (\d+)% of expectations", crop)
        plum = re.findall(r"plum tomatoes [^.]{1,170}our crop came in at (\d+)% of desired", crop)
        check(len(organic) == len(plum) == 1, "Crop scope")
        observed.append([int(organic[0]), int(plum[0])])
    return {
        "organic_and_plum_pct": observed,
        "peeler_tons_per_hour": tons,
        "alternative_counts": [small, large],
        "threshold_pct": [
            float(round(mix_threshold(small, large, p) * 100, 3)) for p in observed[-1]
        ],
    }


def processor(directory):
    reports = {}
    raw = {}
    bulk = {}
    prior_paste = None
    revisions = {}
    changes = {}
    for stamp in ISSUES:
        doc = pages(directory / f"ts{stamp}.pdf")
        a, b, r = totals(doc, stamp)
        reports[stamp] = a, b
        year, month = divmod(stamp, 100)
        if month != 6:
            continue
        raw[year] = r
        prev, cur = paste(doc, year)
        check(prior_paste is None or prior_paste == prev, "Revised bulk table")
        prior_paste = cur
        bulk[year] = paste_flows(prev, cur)
        change = b.changes(a)
        if year > 2022:
            old = reports[stamp - 100][1]
            check(a.pack == old.pack and a.opening == old.opening, "Revised opening or pack")
            if old != a:
                revisions[str(year - 1)] = [a.end - old.end, a.disappearance - old.disappearance]
            for key, i in (("all_bulk", 0), ("bulk_for_sale", 1)):
                moves = [x - y for x, y in zip(bulk[year][i], bulk[year - 1][i], strict=True)]
                check(sum(moves[1:]) == moves[0], "Paste seasons")
                change[key] = moves
            change["if_subtract_all_bulk"] = change["disappearance"] - change["all_bulk"][0]
            change["if_subtract_sale_only"] = change["disappearance"] - change["bulk_for_sale"][0]
        if year >= 2024:
            change["nonresponse"] = response(
                change["pack"], [raw[i] for i in range(year - 2, year + 1)]
            )
        changes[str(year)] = change

    for stamp in (202303, 202403, 202412):
        year = stamp // 100 + int(stamp % 100 == 12)
        a, b = reports[stamp]
        for early, late in zip((a, b), reports[year * 100 + 6], strict=True):
            check(
                (early.pack, early.opening) == (late.pack, late.opening),
                "Changed pack or opening at interim",
            )
        d = b.changes(a)
        d["rest_of_year"] = changes[str(year)]["disappearance"] - d["disappearance"]
        changes[str(year)]["through_" + str(stamp)] = d
    return {
        "annual_changes_by_end": changes,
        "revision_end_and_disappearance": revisions,
        "reported_throughput_pct": [float(r[1] * 100) for r in raw.values()],
        "woodland": woodland(directory),
    }
